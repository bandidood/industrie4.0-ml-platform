"""
Training Pipeline - Industry 4.0 ML Platform
Secure ML training with model signing and provenance tracking
"""

import hashlib
import json
import logging
import subprocess
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

import mlflow
import mlflow.sklearn
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.model_selection import train_test_split

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class TrainingConfig:
    """Training configuration"""
    model_name: str
    experiment_name: str
    n_estimators: int = 100
    max_depth: Optional[int] = None
    random_state: int = 42
    test_size: float = 0.2


@dataclass
class TrainingMetrics:
    """Training metrics"""
    accuracy: float
    precision: float
    recall: float
    f1: float
    training_time_seconds: float


@dataclass
class ModelProvenance:
    """Model provenance metadata"""
    model_name: str
    version: str
    commit_sha: str
    builder: str
    build_timestamp: str
    training_metrics: Dict
    data_hash: str
    model_hash: str
    signature_path: str


class TrainingPipeline:
    """
    Secure ML training pipeline

    Features:
    - MLflow experiment tracking
    - Model signing with Cosign
    - Provenance tracking
    - SBOM generation
    - Automated validation
    """

    def __init__(
        self,
        mlflow_tracking_uri: str,
        cosign_private_key: Path,
        model_registry_path: Path,
        git_repo_path: Optional[Path] = None
    ):
        """
        Initialize training pipeline

        Args:
            mlflow_tracking_uri: MLflow tracking server URI
            cosign_private_key: Path to Cosign private key
            model_registry_path: Path to model registry
            git_repo_path: Path to git repository
        """
        self.mlflow_tracking_uri = mlflow_tracking_uri
        self.cosign_private_key = cosign_private_key
        self.model_registry_path = model_registry_path
        self.git_repo_path = git_repo_path or Path.cwd()

        # Setup MLflow
        mlflow.set_tracking_uri(mlflow_tracking_uri)

        # Ensure registry path exists
        self.model_registry_path.mkdir(parents=True, exist_ok=True)

    def train(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_test: np.ndarray,
        y_test: np.ndarray,
        config: TrainingConfig
    ) -> ModelProvenance:
        """
        Train model with full pipeline

        Steps:
        1. Train model
        2. Evaluate metrics
        3. Log to MLflow
        4. Save model
        5. Sign model with Cosign
        6. Generate provenance
        7. Upload to registry

        Args:
            X_train: Training features
            y_train: Training labels
            X_test: Test features
            y_test: Test labels
            config: Training configuration

        Returns:
            Model provenance metadata
        """
        logger.info(f"Starting training for model: {config.model_name}")

        # Set experiment
        mlflow.set_experiment(config.experiment_name)

        with mlflow.start_run() as run:
            start_time = time.time()

            # Train model
            logger.info("Training model...")
            model = RandomForestClassifier(
                n_estimators=config.n_estimators,
                max_depth=config.max_depth,
                random_state=config.random_state,
                n_jobs=-1
            )
            model.fit(X_train, y_train)

            # Evaluate
            logger.info("Evaluating model...")
            y_pred = model.predict(X_test)

            metrics = TrainingMetrics(
                accuracy=accuracy_score(y_test, y_pred),
                precision=precision_score(y_test, y_pred, average='weighted'),
                recall=recall_score(y_test, y_pred, average='weighted'),
                f1=f1_score(y_test, y_pred, average='weighted'),
                training_time_seconds=time.time() - start_time
            )

            logger.info(f"Metrics: {metrics}")

            # Log to MLflow
            logger.info("Logging to MLflow...")
            mlflow.log_params({
                "n_estimators": config.n_estimators,
                "max_depth": config.max_depth,
                "random_state": config.random_state,
                "model_name": config.model_name
            })

            mlflow.log_metrics({
                "accuracy": metrics.accuracy,
                "precision": metrics.precision,
                "recall": metrics.recall,
                "f1": metrics.f1,
                "training_time": metrics.training_time_seconds
            })

            # Log model to MLflow
            mlflow.sklearn.log_model(
                model,
                artifact_path="model",
                registered_model_name=config.model_name
            )

            # Save model locally for signing
            model_dir = self.model_registry_path / config.model_name
            model_dir.mkdir(parents=True, exist_ok=True)

            model_path = model_dir / "model.pkl"
            mlflow.sklearn.save_model(model, str(model_path))

            # Calculate data hash
            data_hash = self._calculate_data_hash(X_train, y_train)

            # Calculate model hash
            model_hash = self._calculate_file_hash(model_path)

            # Sign model
            logger.info("Signing model with Cosign...")
            signature_path = self._sign_model(model_path)

            # Get git commit
            commit_sha = self._get_git_commit()

            # Generate provenance
            version = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            provenance = ModelProvenance(
                model_name=config.model_name,
                version=version,
                commit_sha=commit_sha,
                builder=self._get_builder_info(),
                build_timestamp=datetime.utcnow().isoformat(),
                training_metrics=asdict(metrics),
                data_hash=data_hash,
                model_hash=model_hash,
                signature_path=str(signature_path)
            )

            # Save provenance metadata
            self._save_provenance(model_dir, provenance)

            # Log provenance to MLflow
            mlflow.log_dict(asdict(provenance), "provenance.json")

            logger.info(f"Training completed. Run ID: {run.info.run_id}")
            logger.info(f"Model saved to: {model_path}")
            logger.info(f"Signature: {signature_path}")

            return provenance

    def _sign_model(self, model_path: Path) -> Path:
        """
        Sign model with Cosign

        Args:
            model_path: Path to model file

        Returns:
            Path to signature file
        """
        signature_path = model_path.with_suffix('.sig')

        try:
            cmd = [
                "cosign", "sign-blob",
                "--key", str(self.cosign_private_key),
                "--output-signature", str(signature_path),
                str(model_path)
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.returncode != 0:
                raise RuntimeError(f"Cosign signing failed: {result.stderr}")

            logger.info(f"Model signed successfully: {signature_path}")
            return signature_path

        except subprocess.TimeoutExpired:
            raise RuntimeError("Cosign signing timeout")
        except Exception as e:
            raise RuntimeError(f"Signing error: {e}")

    def _save_provenance(self, model_dir: Path, provenance: ModelProvenance):
        """
        Save provenance metadata

        Args:
            model_dir: Model directory
            provenance: Provenance metadata
        """
        metadata_path = model_dir / "metadata.json"

        with open(metadata_path, 'w') as f:
            json.dump(asdict(provenance), f, indent=2)

        logger.info(f"Provenance saved to: {metadata_path}")

    def _get_git_commit(self) -> str:
        """Get current git commit SHA"""
        try:
            result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                capture_output=True,
                text=True,
                cwd=self.git_repo_path,
                timeout=10
            )

            if result.returncode == 0:
                return result.stdout.strip()
            else:
                logger.warning("Could not get git commit")
                return "unknown"

        except Exception as e:
            logger.warning(f"Git commit error: {e}")
            return "unknown"

    @staticmethod
    def _get_builder_info() -> str:
        """Get builder information"""
        import os
        import socket

        builder = os.environ.get('USER', 'unknown')
        hostname = socket.gethostname()

        return f"{builder}@{hostname}"

    @staticmethod
    def _calculate_data_hash(X: np.ndarray, y: np.ndarray) -> str:
        """
        Calculate hash of training data

        Args:
            X: Features
            y: Labels

        Returns:
            SHA256 hash
        """
        hasher = hashlib.sha256()
        hasher.update(X.tobytes())
        hasher.update(y.tobytes())
        return hasher.hexdigest()

    @staticmethod
    def _calculate_file_hash(file_path: Path) -> str:
        """Calculate SHA256 hash of file"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()


def main():
    """Example usage"""
    # Configuration
    config = TrainingConfig(
        model_name="predictive_maintenance_model",
        experiment_name="industry40_experiments",
        n_estimators=100,
        max_depth=10
    )

    # Generate sample data (replace with real data)
    np.random.seed(42)
    X = np.random.randn(1000, 20)
    y = np.random.randint(0, 2, 1000)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # Initialize pipeline
    pipeline = TrainingPipeline(
        mlflow_tracking_uri="http://localhost:5000",
        cosign_private_key=Path("cosign.key"),
        model_registry_path=Path("/models")
    )

    # Train (uncomment when ready)
    # provenance = pipeline.train(X_train, y_train, X_test, y_test, config)
    # print(f"Model trained and signed: {provenance.model_hash}")

    logger.info("Training pipeline initialized")


if __name__ == "__main__":
    main()

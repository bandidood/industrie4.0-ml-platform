"""
Model Validation Module - Industry 4.0 ML Platform
Implements 5-stage validation pipeline with security checks
"""

import hashlib
import json
import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import accuracy_score, silhouette_score

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Validation result container"""
    stage: str
    passed: bool
    score: Optional[float] = None
    message: str = ""
    metadata: Dict = None


class ModelValidator:
    """
    Comprehensive model validation with security checks

    Implements:
    1. Signature verification (Cosign)
    2. Poisoning detection (activation clustering)
    3. Performance validation
    4. Drift detection
    5. Fairness checks
    """

    def __init__(
        self,
        cosign_public_key: str,
        min_accuracy: float = 0.85,
        max_latency_ms: float = 100.0,
        drift_threshold: float = 0.05
    ):
        self.cosign_public_key = cosign_public_key
        self.min_accuracy = min_accuracy
        self.max_latency_ms = max_latency_ms
        self.drift_threshold = drift_threshold

    def validate(
        self,
        model_path: Path,
        signature_path: Path,
        test_data: np.ndarray,
        test_labels: np.ndarray,
        reference_data: Optional[np.ndarray] = None
    ) -> List[ValidationResult]:
        """
        Run complete validation pipeline

        Args:
            model_path: Path to model file
            signature_path: Path to Cosign signature
            test_data: Test dataset features
            test_labels: Test dataset labels
            reference_data: Reference data for drift detection

        Returns:
            List of validation results for each stage
        """
        results = []

        # Stage 1: Signature Verification
        logger.info("Stage 1: Verifying model signature...")
        sig_result = self._verify_signature(model_path, signature_path)
        results.append(sig_result)

        if not sig_result.passed:
            logger.error("Signature verification failed. Aborting validation.")
            return results

        # Stage 2: Poisoning Detection
        logger.info("Stage 2: Running poisoning detection...")
        poison_result = self._detect_poisoning(model_path, test_data)
        results.append(poison_result)

        # Stage 3: Performance Validation
        logger.info("Stage 3: Validating performance metrics...")
        perf_result = self._validate_performance(model_path, test_data, test_labels)
        results.append(perf_result)

        # Stage 4: Drift Detection
        if reference_data is not None:
            logger.info("Stage 4: Detecting data drift...")
            drift_result = self._detect_drift(test_data, reference_data)
            results.append(drift_result)

        # Stage 5: Fairness Checks
        logger.info("Stage 5: Running fairness checks...")
        fairness_result = self._check_fairness(model_path, test_data, test_labels)
        results.append(fairness_result)

        return results

    def _verify_signature(self, model_path: Path, signature_path: Path) -> ValidationResult:
        """
        Verify model signature using Cosign

        Args:
            model_path: Path to model file
            signature_path: Path to signature file

        Returns:
            ValidationResult for signature verification
        """
        try:
            # Verify using Cosign
            cmd = [
                "cosign", "verify-blob",
                "--key", self.cosign_public_key,
                "--signature", str(signature_path),
                str(model_path)
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode == 0:
                # Calculate file hash for provenance
                file_hash = self._calculate_hash(model_path)

                return ValidationResult(
                    stage="signature_verification",
                    passed=True,
                    message="Signature verified successfully",
                    metadata={"sha256": file_hash}
                )
            else:
                return ValidationResult(
                    stage="signature_verification",
                    passed=False,
                    message=f"Signature verification failed: {result.stderr}"
                )

        except subprocess.TimeoutExpired:
            return ValidationResult(
                stage="signature_verification",
                passed=False,
                message="Signature verification timeout"
            )
        except Exception as e:
            logger.error(f"Signature verification error: {e}")
            return ValidationResult(
                stage="signature_verification",
                passed=False,
                message=f"Error: {str(e)}"
            )

    def _detect_poisoning(self, model_path: Path, data: np.ndarray) -> ValidationResult:
        """
        Detect potential model poisoning using activation clustering

        Uses k-means clustering on model activations to detect anomalies
        that might indicate backdoor attacks or poisoning.

        Args:
            model_path: Path to model file
            data: Sample data for activation analysis

        Returns:
            ValidationResult for poisoning detection
        """
        try:
            # Extract activations (simplified - would use actual model)
            # In production, load model and extract intermediate layer activations
            activations = self._extract_activations(model_path, data)

            # Cluster activations
            n_clusters = min(5, len(activations) // 10)
            if n_clusters < 2:
                return ValidationResult(
                    stage="poisoning_detection",
                    passed=True,
                    score=1.0,
                    message="Insufficient data for clustering"
                )

            kmeans = KMeans(n_clusters=n_clusters, random_state=42)
            labels = kmeans.fit_predict(activations)

            # Calculate silhouette score
            silhouette = silhouette_score(activations, labels)

            # Low silhouette score might indicate poisoning
            threshold = 0.3
            passed = silhouette > threshold

            return ValidationResult(
                stage="poisoning_detection",
                passed=passed,
                score=float(silhouette),
                message=f"Silhouette score: {silhouette:.3f}",
                metadata={"n_clusters": n_clusters, "threshold": threshold}
            )

        except Exception as e:
            logger.error(f"Poisoning detection error: {e}")
            return ValidationResult(
                stage="poisoning_detection",
                passed=False,
                message=f"Error: {str(e)}"
            )

    def _validate_performance(
        self,
        model_path: Path,
        test_data: np.ndarray,
        test_labels: np.ndarray
    ) -> ValidationResult:
        """
        Validate model performance metrics

        Checks:
        - Accuracy >= min_accuracy
        - Latency <= max_latency_ms

        Args:
            model_path: Path to model file
            test_data: Test features
            test_labels: Test labels

        Returns:
            ValidationResult for performance
        """
        try:
            # Load and run model (simplified)
            predictions, latency_ms = self._run_inference(model_path, test_data)

            # Calculate accuracy
            accuracy = accuracy_score(test_labels, predictions)

            # Check thresholds
            accuracy_passed = accuracy >= self.min_accuracy
            latency_passed = latency_ms <= self.max_latency_ms

            passed = accuracy_passed and latency_passed

            message = f"Accuracy: {accuracy:.3f} (>={self.min_accuracy}), "
            message += f"Latency: {latency_ms:.1f}ms (<={self.max_latency_ms}ms)"

            return ValidationResult(
                stage="performance_validation",
                passed=passed,
                score=accuracy,
                message=message,
                metadata={
                    "accuracy": accuracy,
                    "latency_ms": latency_ms,
                    "accuracy_threshold": self.min_accuracy,
                    "latency_threshold": self.max_latency_ms
                }
            )

        except Exception as e:
            logger.error(f"Performance validation error: {e}")
            return ValidationResult(
                stage="performance_validation",
                passed=False,
                message=f"Error: {str(e)}"
            )

    def _detect_drift(
        self,
        current_data: np.ndarray,
        reference_data: np.ndarray
    ) -> ValidationResult:
        """
        Detect data drift using Kolmogorov-Smirnov test

        Args:
            current_data: Current data distribution
            reference_data: Reference data distribution

        Returns:
            ValidationResult for drift detection
        """
        from scipy.stats import ks_2samp

        try:
            # Run KS test on each feature
            n_features = current_data.shape[1]
            p_values = []

            for i in range(n_features):
                statistic, p_value = ks_2samp(
                    current_data[:, i],
                    reference_data[:, i]
                )
                p_values.append(p_value)

            # Use minimum p-value (most significant drift)
            min_p_value = min(p_values)
            drift_score = 1 - min_p_value

            passed = drift_score < self.drift_threshold

            return ValidationResult(
                stage="drift_detection",
                passed=passed,
                score=drift_score,
                message=f"Drift score: {drift_score:.3f} (threshold: {self.drift_threshold})",
                metadata={
                    "min_p_value": min_p_value,
                    "mean_p_value": np.mean(p_values)
                }
            )

        except Exception as e:
            logger.error(f"Drift detection error: {e}")
            return ValidationResult(
                stage="drift_detection",
                passed=False,
                message=f"Error: {str(e)}"
            )

    def _check_fairness(
        self,
        model_path: Path,
        test_data: np.ndarray,
        test_labels: np.ndarray,
        sensitive_feature_idx: int = 0
    ) -> ValidationResult:
        """
        Check model fairness using disparate impact analysis

        Args:
            model_path: Path to model file
            test_data: Test features
            test_labels: Test labels
            sensitive_feature_idx: Index of sensitive feature

        Returns:
            ValidationResult for fairness
        """
        try:
            predictions, _ = self._run_inference(model_path, test_data)

            # Split by sensitive attribute
            sensitive_attr = test_data[:, sensitive_feature_idx]
            threshold = np.median(sensitive_attr)

            group_a = predictions[sensitive_attr < threshold]
            group_b = predictions[sensitive_attr >= threshold]

            # Calculate selection rates
            rate_a = np.mean(group_a)
            rate_b = np.mean(group_b)

            # Disparate impact ratio (should be close to 1.0)
            if rate_b > 0:
                di_ratio = rate_a / rate_b
            else:
                di_ratio = 0.0

            # Standard threshold is 0.8 (80% rule)
            passed = di_ratio >= 0.8 and di_ratio <= 1.25

            return ValidationResult(
                stage="fairness_check",
                passed=passed,
                score=di_ratio,
                message=f"Disparate impact ratio: {di_ratio:.3f}",
                metadata={
                    "rate_group_a": rate_a,
                    "rate_group_b": rate_b
                }
            )

        except Exception as e:
            logger.error(f"Fairness check error: {e}")
            return ValidationResult(
                stage="fairness_check",
                passed=False,
                message=f"Error: {str(e)}"
            )

    # Helper methods

    @staticmethod
    def _calculate_hash(file_path: Path) -> str:
        """Calculate SHA256 hash of file"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    @staticmethod
    def _extract_activations(model_path: Path, data: np.ndarray) -> np.ndarray:
        """
        Extract model activations (simplified placeholder)

        In production, this would:
        1. Load the actual model
        2. Extract intermediate layer outputs
        3. Return activation vectors
        """
        # Placeholder: use PCA on data as proxy for activations
        from sklearn.decomposition import PCA

        pca = PCA(n_components=min(10, data.shape[1]))
        activations = pca.fit_transform(data)
        return activations

    @staticmethod
    def _run_inference(model_path: Path, data: np.ndarray) -> Tuple[np.ndarray, float]:
        """
        Run model inference (simplified placeholder)

        Returns:
            Tuple of (predictions, latency_ms)
        """
        import time

        # Placeholder: random predictions
        # In production, load actual model and run inference
        start_time = time.time()
        predictions = np.random.randint(0, 2, size=len(data))
        latency_ms = (time.time() - start_time) * 1000

        return predictions, latency_ms


def main():
    """Example usage"""
    # Example validation
    validator = ModelValidator(
        cosign_public_key="cosign.pub",
        min_accuracy=0.85,
        max_latency_ms=100.0
    )

    # Generate sample data
    np.random.seed(42)
    test_data = np.random.randn(100, 20)
    test_labels = np.random.randint(0, 2, 100)
    reference_data = np.random.randn(100, 20)

    # Run validation (without actual model)
    # results = validator.validate(
    #     model_path=Path("model.pkl"),
    #     signature_path=Path("model.sig"),
    #     test_data=test_data,
    #     test_labels=test_labels,
    #     reference_data=reference_data
    # )

    logger.info("Model validator initialized successfully")


if __name__ == "__main__":
    main()

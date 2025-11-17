"""
Drift Detection Module - Industry 4.0 ML Platform
Implements statistical drift detection with multiple methods
"""

import json
import logging
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy import stats
from scipy.spatial.distance import jensenshannon
from scipy.stats import ks_2samp, chi2_contingency

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DriftSeverity(Enum):
    """Drift severity levels"""
    NONE = "none"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class DriftResult:
    """Drift detection result"""
    feature_name: str
    method: str
    score: float
    p_value: Optional[float]
    severity: DriftSeverity
    timestamp: str
    metadata: Dict = None

    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        result = asdict(self)
        result['severity'] = self.severity.value
        return result


class DriftMonitor:
    """
    Multi-method drift detection monitor

    Implements:
    1. Kolmogorov-Smirnov (KS) test - continuous features
    2. Kullback-Leibler (KL) divergence - distributions
    3. Chi-squared test - categorical features
    4. Population Stability Index (PSI)
    """

    def __init__(
        self,
        warning_threshold: float = 0.05,
        critical_threshold: float = 0.15,
        categorical_features: Optional[List[int]] = None
    ):
        """
        Initialize drift monitor

        Args:
            warning_threshold: Threshold for warning alert
            critical_threshold: Threshold for critical alert
            categorical_features: Indices of categorical features
        """
        self.warning_threshold = warning_threshold
        self.critical_threshold = critical_threshold
        self.categorical_features = categorical_features or []

    def detect_drift(
        self,
        reference_data: np.ndarray,
        current_data: np.ndarray,
        feature_names: Optional[List[str]] = None
    ) -> List[DriftResult]:
        """
        Detect drift across all features

        Args:
            reference_data: Reference dataset (training data)
            current_data: Current dataset (production data)
            feature_names: Optional feature names

        Returns:
            List of DriftResult for each feature
        """
        if reference_data.shape[1] != current_data.shape[1]:
            raise ValueError("Reference and current data must have same number of features")

        n_features = reference_data.shape[1]
        if feature_names is None:
            feature_names = [f"feature_{i}" for i in range(n_features)]

        results = []

        for i in range(n_features):
            ref_col = reference_data[:, i]
            cur_col = current_data[:, i]
            feature_name = feature_names[i]

            # Choose appropriate test based on feature type
            if i in self.categorical_features:
                result = self._detect_categorical_drift(ref_col, cur_col, feature_name)
            else:
                # Run multiple tests for continuous features
                ks_result = self._kolmogorov_smirnov_test(ref_col, cur_col, feature_name)
                kl_result = self._kullback_leibler_divergence(ref_col, cur_col, feature_name)
                psi_result = self._population_stability_index(ref_col, cur_col, feature_name)

                results.extend([ks_result, kl_result, psi_result])
                continue

            results.append(result)

        return results

    def _kolmogorov_smirnov_test(
        self,
        reference: np.ndarray,
        current: np.ndarray,
        feature_name: str
    ) -> DriftResult:
        """
        Kolmogorov-Smirnov test for continuous distributions

        Args:
            reference: Reference data
            current: Current data
            feature_name: Name of feature

        Returns:
            DriftResult
        """
        try:
            # Run KS test
            statistic, p_value = ks_2samp(reference, current)

            # Determine severity based on p-value
            if p_value < self.critical_threshold:
                severity = DriftSeverity.CRITICAL
            elif p_value < self.warning_threshold:
                severity = DriftSeverity.WARNING
            else:
                severity = DriftSeverity.NONE

            return DriftResult(
                feature_name=feature_name,
                method="kolmogorov_smirnov",
                score=statistic,
                p_value=p_value,
                severity=severity,
                timestamp=datetime.utcnow().isoformat(),
                metadata={
                    "ref_mean": float(np.mean(reference)),
                    "cur_mean": float(np.mean(current)),
                    "ref_std": float(np.std(reference)),
                    "cur_std": float(np.std(current))
                }
            )

        except Exception as e:
            logger.error(f"KS test error for {feature_name}: {e}")
            return DriftResult(
                feature_name=feature_name,
                method="kolmogorov_smirnov",
                score=0.0,
                p_value=None,
                severity=DriftSeverity.NONE,
                timestamp=datetime.utcnow().isoformat(),
                metadata={"error": str(e)}
            )

    def _kullback_leibler_divergence(
        self,
        reference: np.ndarray,
        current: np.ndarray,
        feature_name: str
    ) -> DriftResult:
        """
        Kullback-Leibler divergence for distribution comparison

        Args:
            reference: Reference data
            current: Current data
            feature_name: Name of feature

        Returns:
            DriftResult
        """
        try:
            # Create histograms
            bins = min(50, len(reference) // 10)
            bins = max(10, bins)  # At least 10 bins

            # Determine bin edges from reference data
            bin_edges = np.histogram_bin_edges(reference, bins=bins)

            # Calculate histograms
            ref_hist, _ = np.histogram(reference, bins=bin_edges, density=True)
            cur_hist, _ = np.histogram(current, bins=bin_edges, density=True)

            # Add small epsilon to avoid log(0)
            epsilon = 1e-10
            ref_hist = ref_hist + epsilon
            cur_hist = cur_hist + epsilon

            # Normalize
            ref_hist = ref_hist / ref_hist.sum()
            cur_hist = cur_hist / cur_hist.sum()

            # Calculate KL divergence
            kl_div = np.sum(cur_hist * np.log(cur_hist / ref_hist))

            # Determine severity
            if kl_div > self.critical_threshold:
                severity = DriftSeverity.CRITICAL
            elif kl_div > self.warning_threshold:
                severity = DriftSeverity.WARNING
            else:
                severity = DriftSeverity.NONE

            return DriftResult(
                feature_name=feature_name,
                method="kullback_leibler",
                score=float(kl_div),
                p_value=None,  # KL divergence doesn't have p-value
                severity=severity,
                timestamp=datetime.utcnow().isoformat(),
                metadata={
                    "bins": bins,
                    "ref_range": [float(reference.min()), float(reference.max())],
                    "cur_range": [float(current.min()), float(current.max())]
                }
            )

        except Exception as e:
            logger.error(f"KL divergence error for {feature_name}: {e}")
            return DriftResult(
                feature_name=feature_name,
                method="kullback_leibler",
                score=0.0,
                p_value=None,
                severity=DriftSeverity.NONE,
                timestamp=datetime.utcnow().isoformat(),
                metadata={"error": str(e)}
            )

    def _population_stability_index(
        self,
        reference: np.ndarray,
        current: np.ndarray,
        feature_name: str
    ) -> DriftResult:
        """
        Population Stability Index (PSI)

        PSI is commonly used in credit scoring to measure distribution shifts.
        PSI < 0.1: No significant change
        PSI < 0.2: Small change
        PSI >= 0.2: Significant change

        Args:
            reference: Reference data
            current: Current data
            feature_name: Name of feature

        Returns:
            DriftResult
        """
        try:
            # Create 10 quantile bins from reference data
            n_bins = 10
            bin_edges = np.percentile(reference, np.linspace(0, 100, n_bins + 1))

            # Ensure unique bin edges
            bin_edges = np.unique(bin_edges)

            # Calculate percentages in each bin
            ref_percents = np.histogram(reference, bins=bin_edges)[0] / len(reference)
            cur_percents = np.histogram(current, bins=bin_edges)[0] / len(current)

            # Add small epsilon to avoid division by zero
            epsilon = 1e-10
            ref_percents = ref_percents + epsilon
            cur_percents = cur_percents + epsilon

            # Calculate PSI
            psi = np.sum((cur_percents - ref_percents) * np.log(cur_percents / ref_percents))

            # Determine severity
            if psi >= 0.2:
                severity = DriftSeverity.CRITICAL
            elif psi >= 0.1:
                severity = DriftSeverity.WARNING
            else:
                severity = DriftSeverity.NONE

            return DriftResult(
                feature_name=feature_name,
                method="population_stability_index",
                score=float(psi),
                p_value=None,
                severity=severity,
                timestamp=datetime.utcnow().isoformat(),
                metadata={
                    "n_bins": len(bin_edges) - 1,
                    "thresholds": {"warning": 0.1, "critical": 0.2}
                }
            )

        except Exception as e:
            logger.error(f"PSI error for {feature_name}: {e}")
            return DriftResult(
                feature_name=feature_name,
                method="population_stability_index",
                score=0.0,
                p_value=None,
                severity=DriftSeverity.NONE,
                timestamp=datetime.utcnow().isoformat(),
                metadata={"error": str(e)}
            )

    def _detect_categorical_drift(
        self,
        reference: np.ndarray,
        current: np.ndarray,
        feature_name: str
    ) -> DriftResult:
        """
        Chi-squared test for categorical features

        Args:
            reference: Reference data
            current: Current data
            feature_name: Name of feature

        Returns:
            DriftResult
        """
        try:
            # Get unique categories
            categories = np.unique(np.concatenate([reference, current]))

            # Create contingency table
            ref_counts = np.array([np.sum(reference == cat) for cat in categories])
            cur_counts = np.array([np.sum(current == cat) for cat in categories])

            # Chi-squared test
            contingency_table = np.array([ref_counts, cur_counts])
            chi2, p_value, dof, expected = chi2_contingency(contingency_table)

            # Determine severity
            if p_value < self.critical_threshold:
                severity = DriftSeverity.CRITICAL
            elif p_value < self.warning_threshold:
                severity = DriftSeverity.WARNING
            else:
                severity = DriftSeverity.NONE

            return DriftResult(
                feature_name=feature_name,
                method="chi_squared",
                score=float(chi2),
                p_value=float(p_value),
                severity=severity,
                timestamp=datetime.utcnow().isoformat(),
                metadata={
                    "n_categories": len(categories),
                    "dof": int(dof)
                }
            )

        except Exception as e:
            logger.error(f"Chi-squared test error for {feature_name}: {e}")
            return DriftResult(
                feature_name=feature_name,
                method="chi_squared",
                score=0.0,
                p_value=None,
                severity=DriftSeverity.NONE,
                timestamp=datetime.utcnow().isoformat(),
                metadata={"error": str(e)}
            )

    def generate_report(self, results: List[DriftResult]) -> Dict:
        """
        Generate drift detection report

        Args:
            results: List of drift results

        Returns:
            Report dictionary
        """
        report = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_checks": len(results),
            "summary": {
                "critical": 0,
                "warning": 0,
                "none": 0
            },
            "results": []
        }

        for result in results:
            report["results"].append(result.to_dict())

            # Update summary
            if result.severity == DriftSeverity.CRITICAL:
                report["summary"]["critical"] += 1
            elif result.severity == DriftSeverity.WARNING:
                report["summary"]["warning"] += 1
            else:
                report["summary"]["none"] += 1

        # Overall status
        if report["summary"]["critical"] > 0:
            report["overall_status"] = "critical"
        elif report["summary"]["warning"] > 0:
            report["overall_status"] = "warning"
        else:
            report["overall_status"] = "healthy"

        return report


def main():
    """Example usage"""
    # Generate sample data
    np.random.seed(42)

    # Reference data (training)
    reference_data = np.random.randn(1000, 5)

    # Current data with slight drift in feature 0
    current_data = np.random.randn(1000, 5)
    current_data[:, 0] += 0.5  # Introduce drift

    # Feature names
    feature_names = ["temperature", "pressure", "vibration", "speed", "current"]

    # Create monitor
    monitor = DriftMonitor(
        warning_threshold=0.05,
        critical_threshold=0.15
    )

    # Detect drift
    results = monitor.detect_drift(reference_data, current_data, feature_names)

    # Generate report
    report = monitor.generate_report(results)

    # Print report
    print(json.dumps(report, indent=2))

    logger.info(f"Drift detection completed. Status: {report['overall_status']}")


if __name__ == "__main__":
    main()

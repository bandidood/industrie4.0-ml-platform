"""
Unit tests for drift detection module
"""

import numpy as np
import pytest
from src.drift_detection.drift_monitor import DriftMonitor, DriftSeverity


class TestDriftMonitor:
    """Tests for DriftMonitor class"""

    def setup_method(self):
        """Setup test fixtures"""
        self.monitor = DriftMonitor(
            warning_threshold=0.05,
            critical_threshold=0.15
        )

    def test_initialization(self):
        """Test monitor initialization"""
        assert self.monitor.warning_threshold == 0.05
        assert self.monitor.critical_threshold == 0.15

    def test_no_drift_detection(self):
        """Test when there is no drift"""
        np.random.seed(42)

        # Same distribution
        reference_data = np.random.randn(1000, 5)
        current_data = np.random.randn(1000, 5)

        results = self.monitor.detect_drift(reference_data, current_data)

        # Most results should show no drift
        none_severity = sum(1 for r in results if r.severity == DriftSeverity.NONE)
        assert none_severity > len(results) * 0.5

    def test_drift_detection(self):
        """Test when there is drift"""
        np.random.seed(42)

        # Reference data
        reference_data = np.random.randn(1000, 5)

        # Current data with significant drift in feature 0
        current_data = np.random.randn(1000, 5)
        current_data[:, 0] += 2.0  # Add significant drift

        results = self.monitor.detect_drift(reference_data, current_data)

        # Should detect drift in feature 0
        feature_0_results = [r for r in results if r.feature_name == "feature_0"]
        critical_results = [r for r in feature_0_results if r.severity == DriftSeverity.CRITICAL]

        assert len(critical_results) > 0

    def test_kolmogorov_smirnov_test(self):
        """Test KS test method"""
        np.random.seed(42)

        reference = np.random.randn(1000)
        current = np.random.randn(1000) + 0.1  # Slight shift

        result = self.monitor._kolmogorov_smirnov_test(reference, current, "test_feature")

        assert result.method == "kolmogorov_smirnov"
        assert result.p_value is not None
        assert 0 <= result.score <= 1

    def test_kullback_leibler_divergence(self):
        """Test KL divergence method"""
        np.random.seed(42)

        reference = np.random.randn(1000)
        current = np.random.randn(1000)

        result = self.monitor._kullback_leibler_divergence(reference, current, "test_feature")

        assert result.method == "kullback_leibler"
        assert result.score >= 0

    def test_population_stability_index(self):
        """Test PSI method"""
        np.random.seed(42)

        reference = np.random.randn(1000)
        current = np.random.randn(1000)

        result = self.monitor._population_stability_index(reference, current, "test_feature")

        assert result.method == "population_stability_index"
        assert result.score >= 0

    def test_generate_report(self):
        """Test report generation"""
        np.random.seed(42)

        reference_data = np.random.randn(1000, 3)
        current_data = np.random.randn(1000, 3)

        results = self.monitor.detect_drift(reference_data, current_data)
        report = self.monitor.generate_report(results)

        assert "timestamp" in report
        assert "total_checks" in report
        assert "summary" in report
        assert "results" in report
        assert "overall_status" in report

        assert report["total_checks"] == len(results)
        assert report["summary"]["critical"] + report["summary"]["warning"] + report["summary"]["none"] == len(results)

    def test_dimension_mismatch(self):
        """Test error handling for dimension mismatch"""
        reference_data = np.random.randn(100, 5)
        current_data = np.random.randn(100, 3)  # Different number of features

        with pytest.raises(ValueError):
            self.monitor.detect_drift(reference_data, current_data)

    def test_categorical_drift(self):
        """Test categorical feature drift detection"""
        monitor = DriftMonitor(categorical_features=[0])

        # Categorical data
        reference = np.array([0, 0, 1, 1, 2, 2] * 100)
        current = np.array([0, 0, 0, 1, 2, 2] * 100)  # Shifted distribution

        reference_data = reference.reshape(-1, 1)
        current_data = current.reshape(-1, 1)

        results = monitor.detect_drift(reference_data, current_data)

        assert len(results) == 1
        assert results[0].method == "chi_squared"

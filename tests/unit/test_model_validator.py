"""
Unit tests for model validation module
"""

import numpy as np
import pytest
from pathlib import Path
from src.validation.model_validator import ModelValidator, ValidationResult


class TestModelValidator:
    """Tests for ModelValidator class"""

    def setup_method(self):
        """Setup test fixtures"""
        self.validator = ModelValidator(
            cosign_public_key="test_cosign.pub",
            min_accuracy=0.85,
            max_latency_ms=100.0
        )

    def test_initialization(self):
        """Test validator initialization"""
        assert self.validator.min_accuracy == 0.85
        assert self.validator.max_latency_ms == 100.0

    def test_calculate_hash(self):
        """Test file hash calculation"""
        # Create temporary file
        test_file = Path("/tmp/test_model.txt")
        test_file.write_text("test content")

        hash_value = self.validator._calculate_hash(test_file)

        assert isinstance(hash_value, str)
        assert len(hash_value) == 64  # SHA256 produces 64 hex characters

        # Clean up
        test_file.unlink()

    def test_detect_poisoning(self):
        """Test poisoning detection"""
        np.random.seed(42)

        # Create test data
        data = np.random.randn(100, 10)
        model_path = Path("/tmp/test_model.pkl")

        result = self.validator._detect_poisoning(model_path, data)

        assert isinstance(result, ValidationResult)
        assert result.stage == "poisoning_detection"
        assert result.score is not None

    def test_validate_performance(self):
        """Test performance validation"""
        np.random.seed(42)

        # Create test data
        test_data = np.random.randn(100, 10)
        test_labels = np.random.randint(0, 2, 100)
        model_path = Path("/tmp/test_model.pkl")

        result = self.validator._validate_performance(model_path, test_data, test_labels)

        assert isinstance(result, ValidationResult)
        assert result.stage == "performance_validation"

    def test_detect_drift(self):
        """Test drift detection"""
        np.random.seed(42)

        # Same distribution
        current_data = np.random.randn(100, 5)
        reference_data = np.random.randn(100, 5)

        result = self.validator._detect_drift(current_data, reference_data)

        assert isinstance(result, ValidationResult)
        assert result.stage == "drift_detection"
        assert result.score is not None

    def test_check_fairness(self):
        """Test fairness checking"""
        np.random.seed(42)

        test_data = np.random.randn(100, 5)
        test_labels = np.random.randint(0, 2, 100)
        model_path = Path("/tmp/test_model.pkl")

        result = self.validator._check_fairness(model_path, test_data, test_labels)

        assert isinstance(result, ValidationResult)
        assert result.stage == "fairness_check"

    def test_extract_activations(self):
        """Test activation extraction"""
        np.random.seed(42)

        data = np.random.randn(100, 20)
        model_path = Path("/tmp/test_model.pkl")

        activations = self.validator._extract_activations(model_path, data)

        assert isinstance(activations, np.ndarray)
        assert len(activations) == len(data)

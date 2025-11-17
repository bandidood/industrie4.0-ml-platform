# Industry 4.0 ML Platform - Source Code

## Structure

```
src/
├── training/           # Model training pipeline with Cosign signing
├── inference/          # Secure inference server with signature validation
├── validation/         # 5-stage model validation pipeline
├── drift_detection/    # Statistical drift monitoring
└── utils/             # Utilities including incident response automation
```

## Components

### Training Pipeline (`training/training_pipeline.py`)

Secure ML training with:
- MLflow experiment tracking
- Model signing with Cosign
- Provenance tracking
- Automated SBOM generation

**Usage:**
```python
from src.training.training_pipeline import TrainingPipeline, TrainingConfig

config = TrainingConfig(
    model_name="predictive_maintenance",
    experiment_name="industry40"
)

pipeline = TrainingPipeline(
    mlflow_tracking_uri="http://localhost:5000",
    cosign_private_key=Path("cosign.key"),
    model_registry_path=Path("/models")
)

provenance = pipeline.train(X_train, y_train, X_test, y_test, config)
```

### Inference Server (`inference/inference_server.py`)

Production inference service with:
- Signature verification before model loading
- Prometheus metrics
- Distributed tracing support
- Rate limiting

**Usage:**
```python
from src.inference.inference_server import InferenceServer

server = InferenceServer(
    model_registry_path=Path("/models"),
    cosign_public_key=Path("cosign.pub")
)

server.run(host="0.0.0.0", port=8080)
```

**API Endpoints:**
- `POST /predict` - Run inference
- `GET /health` - Health check
- `GET /ready` - Readiness check
- `GET /metrics` - Prometheus metrics
- `GET /models` - List loaded models

### Model Validator (`validation/model_validator.py`)

5-stage validation pipeline:
1. Signature verification (Cosign)
2. Poisoning detection (activation clustering)
3. Performance validation (accuracy, latency)
4. Drift detection (KS test, KL divergence)
5. Fairness checks (disparate impact)

**Usage:**
```python
from src.validation.model_validator import ModelValidator

validator = ModelValidator(
    cosign_public_key="cosign.pub",
    min_accuracy=0.85,
    max_latency_ms=100.0
)

results = validator.validate(
    model_path=Path("model.pkl"),
    signature_path=Path("model.sig"),
    test_data=X_test,
    test_labels=y_test
)
```

### Drift Monitor (`drift_detection/drift_monitor.py`)

Multi-method drift detection:
- Kolmogorov-Smirnov test (continuous features)
- Kullback-Leibler divergence
- Population Stability Index (PSI)
- Chi-squared test (categorical features)

**Usage:**
```python
from src.drift_detection.drift_monitor import DriftMonitor

monitor = DriftMonitor(
    warning_threshold=0.05,
    critical_threshold=0.15
)

results = monitor.detect_drift(reference_data, current_data, feature_names)
report = monitor.generate_report(results)
```

### Incident Response (`utils/incident_response.py`)

Automated incident handling:
- Model rollback
- Alerting (Slack, PagerDuty)
- Model quarantine
- Automated recovery

**Usage:**
```python
from src.utils.incident_response import IncidentResponseAutomation, Incident

irs = IncidentResponseAutomation(
    slack_webhook="https://hooks.slack.com/...",
    pagerduty_token="YOUR_TOKEN"
)

incident = Incident(
    incident_id="INC-001",
    incident_type=IncidentType.MODEL_DRIFT,
    severity=IncidentSeverity.CRITICAL,
    model_name="my_model",
    description="Critical drift detected",
    timestamp=datetime.utcnow().isoformat(),
    metadata={"drift_score": 0.25}
)

irs.handle_incident(incident)
```

## Installation

```bash
pip install -r requirements.txt
```

## Testing

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run specific test file
pytest tests/unit/test_drift_monitor.py
```

## Docker

```bash
# Build image
docker build -t industrie40/inference-server:v1.0.0 .

# Run container
docker run -p 8080:8080 \
  -v /models:/models:ro \
  -v /keys:/keys:ro \
  industrie40/inference-server:v1.0.0
```

## Security

All components implement security best practices:
- Model signature verification with Cosign
- Non-root container execution
- Read-only root filesystem
- No privilege escalation
- Secrets management via Kubernetes secrets

## Monitoring

Components expose Prometheus metrics:
- `inference_requests_total` - Total inference requests
- `inference_latency_seconds` - Inference latency histogram
- `signature_verifications_total` - Signature verification counter

## Contributing

See main repository README for contribution guidelines.

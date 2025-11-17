# SLSA (Supply-chain Levels for Software Artifacts)

## Overview

Ce projet implémente les niveaux SLSA pour garantir l'intégrité de la supply chain logicielle, de la construction des modèles ML jusqu'au déploiement en production.

## SLSA Levels Implementation

### SLSA Level 1: Documentation du processus de build ✅
- **Status**: Implémenté
- **Requirements**:
  - Provenance générée pour chaque artifact
  - Build process documenté
  - Traçabilité des sources

**Implementation**:
```yaml
# Chaque modèle inclut un fichier provenance.json
{
  "model": {
    "name": "predictive-maintenance",
    "version": "v1.2.3",
    "hash": "sha256:abc123...",
    "algorithm": "SHA256"
  },
  "build": {
    "timestamp": "2024-11-16T23:00:00Z",
    "builder": "GitHub Actions",
    "commit": "abc123def456",
    "branch": "main",
    "author": "ml-engineer@example.com"
  }
}
```

### SLSA Level 2: Authentification du build service ✅
- **Status**: Implémenté
- **Requirements**:
  - Build service authentifié
  - Provenance signée cryptographiquement
  - Horodatage des builds

**Implementation**:
- GitHub Actions avec OIDC tokens
- Cosign pour signature des artifacts
- Timestamping via RFC 3161

```bash
# Signature avec horodatage
cosign sign-blob --key cosign.key \
  --timestamp-server https://timestamp.example.com \
  --output-signature model.sig \
  model.pkl
```

### SLSA Level 3: Build hermétique et reproductible 🚧
- **Status**: En cours d'implémentation
- **Requirements**:
  - Build environment isolé et reproductible
  - Inputs déclarés explicitement
  - Build steps audités

**Implementation**:
```yaml
# .github/workflows/hermetic-build.yaml
name: Hermetic ML Model Build

on:
  push:
    branches: [main]

jobs:
  build:
    runs-on: ubuntu-latest
    container:
      image: registry.example.com/build-env:pinned-sha256
      options: --read-only --tmpfs /tmp
    
    steps:
      - name: Checkout at exact SHA
        uses: actions/checkout@v4
        with:
          ref: ${{ github.sha }}
      
      - name: Verify dependencies checksums
        run: |
          sha256sum -c requirements.txt.sha256
      
      - name: Build in isolated environment
        run: |
          # No network access after dependency download
          python -m pip install --no-index --find-links ./deps -r requirements.txt
          python train_model.py --deterministic
      
      - name: Generate provenance
        uses: slsa-framework/slsa-github-generator@v1.9.0
        with:
          attestation-name: model-provenance
```

### SLSA Level 4: Two-party review 📋
- **Status**: Planifié
- **Requirements**:
  - Révision par au moins 2 personnes distinctes
  - Protection des branches
  - Audit trail complet

**Implementation Plan**:
```yaml
# Branch protection rules
main:
  required_reviews: 2
  required_signatures: true
  restrict_pushes: true
  
# Approval workflow
approval_gate:
  reviewers:
    - ml-lead@example.com
    - security-team@example.com
  require_both: true
  timeout: 48h
```

## Pipeline Attestations

### Model Training Pipeline

```mermaid
graph TD
    A[Source Code] --> B[Hermetic Build]
    B --> C[Model Training]
    C --> D[Generate SBOM]
    D --> E[Sign with Cosign]
    E --> F[Create Attestation]
    F --> G[Upload to Registry]
    G --> H[Validation Pipeline]
    H --> I[Production Deployment]
```

### Attestation Format

```json
{
  "_type": "https://in-toto.io/Statement/v0.1",
  "subject": [
    {
      "name": "predictive-maintenance-model",
      "digest": {
        "sha256": "abc123..."
      }
    }
  ],
  "predicateType": "https://slsa.dev/provenance/v0.2",
  "predicate": {
    "builder": {
      "id": "https://github.com/slsa-framework/slsa-github-generator/.github/workflows/builder_go_slsa3.yml@refs/tags/v1.9.0"
    },
    "buildType": "https://github.com/slsa-framework/slsa-github-generator@v1",
    "invocation": {
      "configSource": {
        "uri": "git+https://github.com/bandidood/industrie4.0-ml-platform@refs/heads/main",
        "digest": {
          "sha1": "abc123..."
        },
        "entryPoint": ".github/workflows/train-model.yaml"
      }
    },
    "materials": [
      {
        "uri": "git+https://github.com/bandidood/industrie4.0-ml-platform",
        "digest": {
          "sha1": "abc123..."
        }
      },
      {
        "uri": "pkg:pypi/scikit-learn@1.3.0",
        "digest": {
          "sha256": "def456..."
        }
      }
    ]
  }
}
```

## Verification Workflow

```bash
#!/bin/bash
# verify-slsa-compliance.sh

echo "Verifying SLSA compliance for model..."

MODEL_IMAGE="registry.example.com/ml/inference:v1.2.3"

# 1. Verify image signature
echo "1. Verifying image signature..."
cosign verify --key cosign.pub $MODEL_IMAGE

# 2. Download and verify SBOM
echo "2. Verifying SBOM..."
cosign download sbom $MODEL_IMAGE > sbom.json
python sbom/verify-sbom.py sbom.json

# 3. Verify SLSA provenance
echo "3. Verifying SLSA provenance..."
cosign download attestation $MODEL_IMAGE > attestation.json
slsa-verifier verify-image $MODEL_IMAGE \
  --provenance-path attestation.json \
  --source-uri github.com/bandidood/industrie4.0-ml-platform

# 4. Check builder identity
echo "4. Checking builder identity..."
jq '.predicate.builder.id' attestation.json | grep "slsa-github-generator"

# 5. Verify materials integrity
echo "5. Verifying materials..."
jq '.predicate.materials[]' attestation.json

echo "✅ SLSA compliance verified"
```

## Compliance Matrix

| SLSA Level | Requirement | Status | Implementation |
|------------|-------------|--------|----------------|
| L1 | Build provenance | ✅ | `provenance.json` generated |
| L1 | Documented process | ✅ | CI/CD workflows documented |
| L2 | Authenticated builder | ✅ | GitHub OIDC + Cosign |
| L2 | Signed provenance | ✅ | Cosign signatures |
| L2 | Timestamped | ✅ | RFC 3161 timestamps |
| L3 | Hermetic build | 🚧 | In progress |
| L3 | Reproducible | 🚧 | Deterministic training |
| L3 | Isolated environment | 🚧 | Container isolation |
| L4 | Two-party review | 📋 | Planned |
| L4 | Protected branches | 📋 | Planned |

## Commands

### Generate SLSA Provenance

```bash
# Using slsa-github-generator
gh workflow run .github/workflows/train-model.yaml

# Manually generate provenance
python governance/slsa/generate-provenance.py \
  --artifact model.pkl \
  --builder "GitHub Actions" \
  --commit $(git rev-parse HEAD) \
  --output provenance.json
```

### Verify SLSA Attestation

```bash
# Install slsa-verifier
go install github.com/slsa-framework/slsa-verifier/v2/cli/slsa-verifier@latest

# Verify container image
slsa-verifier verify-image registry.example.com/ml/inference:v1.2.3 \
  --source-uri github.com/bandidood/industrie4.0-ml-platform \
  --source-tag v1.2.3

# Verify model artifact
slsa-verifier verify-artifact model.pkl \
  --provenance-path provenance.json \
  --source-uri github.com/bandidood/industrie4.0-ml-platform
```

### Continuous Compliance Monitoring

```bash
# Run daily SLSA compliance check
kubectl create cronjob slsa-compliance-check \
  --image=registry.example.com/tools/slsa-verifier:latest \
  --schedule="0 2 * * *" \
  --restart=OnFailure \
  -- /scripts/verify-all-models.sh
```

## Integration with Gatekeeper

Les policies Gatekeeper vérifient automatiquement la conformité SLSA:

```rego
# governance/gatekeeper/slsa-policy.rego
package slsa

violation[{"msg": msg}] {
  container := input.review.object.spec.containers[_]
  not has_slsa_attestation(container.image)
  msg := sprintf("Image %v missing SLSA attestation", [container.image])
}

has_slsa_attestation(image) {
  # Verify attestation exists and is valid
  attestation := cosign.get_attestation(image)
  attestation.predicateType == "https://slsa.dev/provenance/v0.2"
  attestation.predicate.builder.id != ""
}
```

## References

- [SLSA Specification](https://slsa.dev/spec/v1.0/)
- [SLSA GitHub Generator](https://github.com/slsa-framework/slsa-github-generator)
- [In-Toto Attestations](https://in-toto.io/attestations/)
- [Sigstore Cosign](https://docs.sigstore.dev/cosign/overview/)

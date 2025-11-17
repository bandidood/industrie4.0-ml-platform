# Industry 4.0 ML Platform - Index Complet

## 📚 Documentation Principale

| Fichier | Description | Audience |
|---------|-------------|----------|
| `README.md` | Vue d'ensemble, architecture, installation | Tous |
| `WARP.md` | Guide opérationnel pour WARP AI assistant | DevOps, ML Engineers |
| `docs/SECURITY-CONTROLS.md` | Contrôles de sécurité transverses détaillés | Security, Compliance |
| `LICENSE` | Licence MIT | Légal |

## 🏗️ Architecture & Déploiement

### Phases de Déploiement

| Script | Phase | Description |
|--------|-------|-------------|
| `deployment-phases/phase-0-edge-mapping.sh` | Phase 0 | Edge IoT/Gateway mapping (MQTT, OPC-UA) |
| `deployment-phases/phase-1-cluster-isolation.sh` | Phase 1 | Isolation clusters training/production |
| `deployment-phases/phase-2-model-security.sh` | Phase 2 | Model security pipeline (Cosign, MLflow) |
| `deployment-phases/phase-3-production.sh` | Phase 3 | Production deployment avec GPU |
| `deployment-phases/phase-4-incident-response.sh` | Phase 4 | Incident response & monitoring |

### Clusters & Manifests

**Edge Cluster** (`clusters/edge/`):
- `configs/k3s-config.yaml` - Configuration k3s léger
- `configs/mqtt-gateway.yaml` - MQTT Gateway avec TLS
- `configs/opcua-gateway.yaml` - OPC-UA Gateway SignAndEncrypt
- `manifests/network-policy.yaml` - Network policies edge

**Training Cluster** (`clusters/training/`):
- `manifests/rbac.yaml` - RBAC pour ML engineers
- `manifests/network-policy.yaml` - Isolation + DENY vers production
- `manifests/resource-quotas.yaml` - CPU:500, Mem:2Ti, GPU:20
- `configs/data-access-policy.yaml` - Accès read-only data lake

**Production Cluster** (`clusters/production/`):
- `manifests/inference-deployment.yaml` - ML inference avec GPU
- `manifests/rbac.yaml` - RBAC production
- `manifests/network-policy.yaml` - Ingress public, egress limité
- `manifests/resource-quotas.yaml` - CPU:400, Mem:1Ti, GPU:30

## 🔒 Sécurité

### Supply Chain Security

**SBOM** (`sbom/`):
- `sbom-config.yaml` - Configuration CycloneDX 1.5
- Scripts: `verify-sbom.py`, `merge-sboms.py`
- Génération automatique: Syft + Trivy

**Admission Control** (`governance/gatekeeper/`):
- `policies.yaml` - 5 constraint templates OPA
  - K8sRequireSBOM
  - K8sRequireSignedImages
  - K8sDenyPrivileged
  - K8sRequireResources
  - K8sTrustedRegistries

**SLSA Compliance** (`governance/slsa/`):
- `README.md` - Documentation SLSA levels
- Status: Level 2 ✅, Target: Level 3 🚧

### Image Signing

**Model Signing** (`security/signing/`):
- `model-signing-pipeline.yaml` - Workflow Cosign
- Algorithme: ECDSA-P256, Hash: SHA256
- Provenance tracking avec metadata

**Policies** (`security/policies/`):
- Policies de sécurité additionnelles

## 🏭 Infrastructure

**Network Policies** (`infrastructure/network-policies/`):
- `ddos-protection.yaml` - Rate limiting, WAF

**RBAC** (`infrastructure/rbac/`):
- Rôles et bindings pour tous namespaces

**Quotas** (`infrastructure/quotas/`):
- Resource quotas par cluster

## 🤖 ML Pipeline

### Model Registry

**MLflow** (`model-registry/mlflow/`):
- `deployment.yaml` - MLflow deployment
- Versioning, provenance tracking

**Seldon** (`model-registry/seldon/`):
- Serving infrastructure (optionnel)

### Pipelines

**ETL** (`pipelines/etl/`):
- `kafka-pipeline.yaml` - Kafka 3-node cluster
- Transformation données IoT

**Model Validation** (`pipelines/model-validation/`):
- `validation-pipeline.yaml` - 5-step validation
  1. Signature verification
  2. Poisoning detection (activation clustering)
  3. Performance validation (acc ≥ 85%, latency ≤ 100ms)
  4. Drift detection (KS test, KL divergence)
  5. Fairness checks

## 📊 Observabilité

### Stack Corrélé

**Observability** (`observability/correlation/`):
- `observability-stack.yaml` - Stack complet
  - Elasticsearch (SIEM)
  - Kibana (UI)
  - Jaeger (Distributed tracing)
  - OpenTelemetry Collector
  - Prometheus (Metrics)
  - Grafana (Dashboards)
- `deploy-observability.sh` - Déploiement automatisé

### Monitoring

**Drift Detection** (`monitoring/drift-detection/`):
- `drift-monitor.yaml` - Hourly checks
- KS test, KL divergence
- Alerting si drift > 0.2

**Alerting** (`monitoring/alerting/`):
- Configuration PagerDuty
- Routing intelligent par type d'incident

## 🚨 Incident Response

### Playbooks

**Model Rollback** (`incident-response/playbooks/`):
- `model-rollback.yaml` - Automated rollback
- Triggers: accuracy < 70%, drift > 0.2, error_rate > 10%

**Scripts** (`incident-response/scripts/`):
- Scripts d'automatisation incident response

### Runbooks

**RTO/RPO** (`runbooks/rto-rpo/`):
- Procédures de recovery
- RTO: 15min, RPO: 5min

**OT Incidents** (`runbooks/ot-incidents/`):
- Playbooks spécifiques OT/ICS
- Device compromise, protocol attacks

**Data Breach** (`runbooks/data-breach/`):
- Procédures RGPD compliance
- Notification 72h

## 🧪 Tests

### Security Tests

**Test Suite** (`tests/security/`):
- Unit tests + SCA
- SAST (SonarQube, Checkmarx)
- Secret scanning (Gitleaks, TruffleHog)

**Red Team** (`tests/red-team/`):
- Attack scenarios trimestriels
- Model poisoning, container escape, privilege escalation

## 📈 KPIs & Compliance

### KPIs Dashboard

**Metrics** (`kpis/`):
- MTTD: < 5 minutes
- MTTR: < 15 minutes
- SBOM coverage: 100%
- Signature coverage: 100%
- NetworkPolicy violations tracking
- Model drift rate: < 1/1000 inferences
- Node compliance: kube-bench score > 90

### Compliance

**Mapping** (`compliance/`):
- `rgpd-mapping.md` - RGPD compliance
- `iec62443-checklist.md` - IEC 62443 OT security
- `nis2-compliance.md` - NIS2 directive

## 🛠️ Templates & Automation

### Terraform

**Infrastructure as Code** (`templates/terraform/`):
- Déploiement multi-cloud
- Modules: VPC, K8s, Storage, Networking

### Helm Charts

**Helm Packages** (`templates/helm/`):
- Charts pour tous composants
- Values files par environnement

## 📐 Diagrammes

**Architecture Visuelle** (`diagrams/`):
- Architecture logique SVG/PNG
- Data flow diagrams
- Security zones
- Network topology

## 🔑 IAM

### OIDC/SSO

**Authentication** (`iam/oidc/`):
- Configuration Auth0/Okta/Keycloak
- MFA policies

### Ephemeral Credentials

**Token Management** (`iam/ephemeral-creds/`):
- Short-lived tokens (1h)
- Just-in-time privilege elevation

## 🛡️ Vulnerability Management

### Scanners

**Image Scanning** (`vulnerability-management/scanners/`):
- `trivy-config.yaml` - Trivy daily scans
- Severity blocking: CRITICAL

### Patching

**Update Strategy** (`vulnerability-management/patches/`):
- `rolling-upgrade.sh` - Immutable infrastructure
- No in-place patching
- Rebuild → Sign → SBOM → Deploy

## 📝 Conventions

### Naming

- **Namespaces**: `ml-training`, `ml-inference`, `edge-ingestion`, `model-registry`, `observability`
- **Labels**: `zone=<edge|training|production>`, `workload=<training|inference>`
- **Images**: `registry.example.com/<component>:<version>`

### Versioning

- **Semantic versioning**: v1.2.3
- **Git tags**: Synchronized avec image tags
- **SBOM versioning**: CycloneDX 1.5

### Security

- **All production images**: MUST be signed
- **All production images**: MUST have SBOM
- **All deployments**: MUST have resource limits
- **All clusters**: Network policies default deny

## 🚀 Quick Start

```bash
# 1. Clone repo
git clone https://github.com/bandidood/industrie4.0-ml-platform.git
cd industrie4.0-ml-platform

# 2. Configure contexts
kubectl config use-context training-cluster
kubectl config use-context production-cluster
kubectl config use-context edge-cluster

# 3. Deploy phase by phase
./deployment-phases/phase-0-edge-mapping.sh
./deployment-phases/phase-1-cluster-isolation.sh
./deployment-phases/phase-2-model-security.sh
./deployment-phases/phase-3-production.sh
./deployment-phases/phase-4-incident-response.sh

# 4. Deploy observability stack
kubectl apply -f observability/correlation/observability-stack.yaml

# 5. Apply Gatekeeper policies
kubectl apply -f governance/gatekeeper/policies.yaml

# 6. Verify deployment
kubectl get all -n ml-training
kubectl get all -n ml-inference
kubectl get all -n observability
```

## 📞 Support

- **ML Team**: ml-team@example.com
- **Security**: security@example.com
- **Operations**: ops@example.com
- **Documentation**: Ce repo + `docs/`

## 🔄 Maintenance

### Daily
- Vulnerability scans automatiques
- Drift detection checks
- Backup verification

### Weekly
- Security KPIs review
- Incident postmortems
- Capacity planning

### Quarterly
- Red Team tests
- Compliance audits
- Architecture review

---

**Last updated**: 2024-11-16  
**Version**: 1.0.0  
**License**: MIT

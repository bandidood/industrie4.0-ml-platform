# Contrôles de Sécurité Transverses

## Vue d'ensemble

Ce document décrit les contrôles de sécurité transverses implémentés dans l'Industry 4.0 ML Platform, couvrant la supply chain logicielle, l'observabilité, IAM, la gestion des vulnérabilités, et les KPIs de sécurité.

## 1. Gestion de la Supply Chain Logicielle

### SBOM (Software Bill of Materials)

**Format**: CycloneDX 1.5  
**Outils**: Syft, Trivy  
**Couverture**: 100% des images de production

**Processus**:
1. Génération automatique SBOM lors du build (CI/CD)
2. Signature cryptographique avec Cosign
3. Attachement au container image
4. Vérification obligatoire avant déploiement

**Commandes**:
```bash
# Génération
syft packages docker:image:tag -o cyclonedx-json > sbom.json

# Signature
cosign sign-blob --key cosign.key sbom.json --output-signature sbom.sig

# Vérification
python sbom/verify-sbom.py sbom.json sbom.sig cosign.pub
```

**Fichiers**:
- `sbom/sbom-config.yaml` - Configuration génération SBOM
- `sbom/verify-sbom.py` - Script de vérification
- `.github/workflows/generate-sbom.yaml` - CI/CD workflow

### Image Signing (Cosign)

**Algorithme**: ECDSA-P256  
**Hash**: SHA256  
**Keyless signing**: Supporté via Sigstore

**Politique**:
- ✅ **Production**: Signature OBLIGATOIRE
- ✅ **Training**: Signature RECOMMANDÉE
- ⚠️ **Development**: Signature OPTIONNELLE

**Vérification**:
```bash
# Vérifier image signée
cosign verify --key cosign.pub registry.example.com/ml/inference:v1.2.3

# Vérifier avec Rekor (transparency log)
cosign verify registry.example.com/ml/inference:v1.2.3

# Attacher attestation
cosign attest --key cosign.key --predicate attestation.json image:tag
```

### Admission Controller (Gatekeeper)

**Version**: OPA Gatekeeper 3.14  
**Policies actives**: 5 constraint templates

**Contraintes implémentées**:

1. **K8sRequireSBOM**: SBOM obligatoire pour `ml-inference`, `edge-ingestion`
2. **K8sRequireSignedImages**: Images signées obligatoires en production
3. **K8sDenyPrivileged**: Interdiction containers privilégiés
4. **K8sRequireResources**: Limits/requests CPU/Memory obligatoires
5. **K8sTrustedRegistries**: Liste blanche de registries autorisés

**Test des policies**:
```bash
# Déployer Gatekeeper
kubectl apply -f governance/gatekeeper/policies.yaml

# Tester (doit échouer)
kubectl apply -f test-unsigned-deployment.yaml --dry-run=server

# Voir violations
kubectl get constraints
kubectl describe k8srequiresbom require-sbom-production
```

**Fichiers**:
- `governance/gatekeeper/policies.yaml` - Policies OPA
- `governance/gatekeeper/deploy-gatekeeper.sh` - Script de déploiement

### SLSA Levels

**Status actuel**: SLSA Level 2 ✅  
**Target**: SLSA Level 3 🚧  
**Long-terme**: SLSA Level 4 📋

| Level | Requirement | Status | Implementation |
|-------|-------------|--------|----------------|
| L1 | Build provenance | ✅ | `provenance.json` |
| L1 | Documented process | ✅ | CI/CD workflows |
| L2 | Authenticated builder | ✅ | GitHub OIDC |
| L2 | Signed provenance | ✅ | Cosign |
| L2 | Timestamped | ✅ | RFC 3161 |
| L3 | Hermetic build | 🚧 | En cours |
| L3 | Reproducible | 🚧 | Deterministic training |
| L4 | Two-party review | 📋 | Planifié |

**Vérification SLSA**:
```bash
# Installer slsa-verifier
go install github.com/slsa-framework/slsa-verifier/v2/cli/slsa-verifier@latest

# Vérifier image
slsa-verifier verify-image registry.example.com/ml/inference:v1.2.3 \
  --source-uri github.com/bandidood/industrie4.0-ml-platform \
  --source-tag v1.2.3

# Inspecter provenance
cosign download attestation image:tag > attestation.json
jq '.predicate.builder.id' attestation.json
```

**Documentation**: `governance/slsa/README.md`

## 2. Observabilité Corrélée

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Applications                            │
│  (ML Inference, Training, Edge Gateways)                    │
└────────────────────────┬────────────────────────────────────┘
                         │ OTLP, Jaeger, Prometheus
                         ↓
┌─────────────────────────────────────────────────────────────┐
│              OpenTelemetry Collector                        │
│  • Logs enrichment with trace_id                            │
│  • Metrics correlation                                      │
│  • Security context injection                               │
└─────┬───────────────────┬──────────────────┬────────────────┘
      │                   │                  │
      ↓                   ↓                  ↓
┌──────────┐    ┌────────────────┐    ┌──────────────┐
│ Elastic  │    │     Jaeger     │    │  Prometheus  │
│   SIEM   │    │   (Tracing)    │    │  (Metrics)   │
└─────┬────┘    └────────┬───────┘    └──────┬───────┘
      │                  │                    │
      └──────────────────┴────────────────────┘
                         │
                         ↓
              ┌────────────────────┐
              │      Grafana       │
              │ Unified Dashboards │
              └────────────────────┘
                         │
                         ↓
              ┌────────────────────┐
              │    PagerDuty       │
              │  Smart Alerting    │
              └────────────────────┘
```

### Composants

**SIEM (Elasticsearch + Kibana)**:
- 3-node Elasticsearch cluster
- 90 jours de rétention des logs
- Audit logging activé
- Index: `filebeat-*`, `otel-logs-*`, `jaeger-*`

**Distributed Tracing (Jaeger)**:
- Backend: Elasticsearch
- Sampling rate: 100% (production critique)
- Trace retention: 7 jours
- Propagation: W3C Trace Context

**Metrics (Prometheus)**:
- Scrape interval: 30s
- Retention: 15 jours
- Remote write vers long-term storage
- High availability: 2 replicas

**Unified Collection (OpenTelemetry)**:
- OTLP receivers: gRPC (4317), HTTP (4318)
- Processors: batch, attributes, transform
- Exporters: Elasticsearch, Jaeger, Prometheus, PagerDuty

### Corrélation Logs-Traces-Metrics

**Enrichissement automatique**:
```yaml
# Tous les logs incluent
correlation.trace_id: "abc123..."
correlation.span_id: "def456..."
service.name: "ml-inference"
service.namespace: "ml-inference"
service.instance.id: "pod-xyz"
```

**Requêtes corrélées**:
```bash
# 1. Trouver logs par trace_id
curl -X GET "https://elasticsearch:9200/filebeat-*/_search" \
  -d '{"query": {"match": {"correlation.trace_id": "abc123"}}}'

# 2. Récupérer trace complète
curl http://jaeger:16686/api/traces/abc123

# 3. Métriques corrélées
curl 'http://prometheus:9090/api/v1/query' \
  --data 'query=rate(http_requests{trace_id="abc123"}[5m])'
```

### PagerDuty Integration

**Routing intelligent**:
| Alert Type | Severity | Receiver | Action |
|------------|----------|----------|--------|
| Model failure | Critical | ML oncall | Page immediately |
| Security incident | Critical | Security team | Page + incident |
| OT/ICS issue | Critical | OT team | Page + escalate |
| Model drift | Warning | ML team | Email |
| Resource exhaustion | High | Platform team | Slack + email |

**Configuration**:
```bash
# Créer secrets PagerDuty
kubectl create secret generic pagerduty-keys \
  --from-literal=ML_KEY=$PAGERDUTY_ML_KEY \
  --from-literal=SECURITY_KEY=$PAGERDUTY_SECURITY_KEY \
  --from-literal=OT_KEY=$PAGERDUTY_OT_KEY \
  -n observability
```

**Fichiers**:
- `observability/correlation/observability-stack.yaml` - Stack complet
- `observability/correlation/deploy-observability.sh` - Déploiement

## 3. IAM et Gestion des Identités

### OIDC SSO (Planifié 📋)

**Provider**: Auth0 / Okta / Keycloak  
**Protocole**: OAuth 2.0 + OIDC  
**MFA**: TOTP, WebAuthn, SMS

### Ephemeral Credentials

**Durée de vie**: 1 heure (configurable)  
**Renouvellement**: Auto via refresh tokens  
**Révocation**: Immédiate

**Architecture**:
```bash
# Kubernetes ServiceAccount tokens (short-lived)
apiVersion: v1
kind: ServiceAccount
metadata:
  name: ml-engineer
  annotations:
    eks.amazonaws.com/role-arn: arn:aws:iam::123456789:role/ml-engineer
```

**Workflow**:
1. User authentifié via SSO
2. Token OIDC échangé contre ServiceAccount token
3. Token expiré après 1h
4. Auto-renouvellement si session active

### Just-in-Time Privilege Elevation

**Principe**: Privilèges minimums par défaut, élévation temporaire sur demande

**Implémentation**:
```yaml
# RoleBinding temporaire (TTL 2h)
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: emergency-admin-access
  annotations:
    ttl: "2h"
    approved-by: "security-lead@example.com"
    reason: "Incident response - Model rollback"
subjects:
- kind: User
  name: ml-engineer@example.com
roleRef:
  kind: ClusterRole
  name: admin
```

**Fichiers**:
- `iam/oidc/oidc-config.yaml` - Configuration SSO
- `iam/ephemeral-creds/token-manager.yaml` - Gestion tokens

## 4. Patch & Vulnerability Management

### Scanners

**Container Images**: Trivy, Grype  
**Fréquence**: Daily scan automatique  
**Severity blocking**: CRITICAL (>= 9.0 CVSS)

**Host/Node scanning**: Falco, Anchore  
**Fréquence**: Continuous monitoring

### Process de Patch

```mermaid
graph LR
    A[Vulnerability Detected] --> B{Severity}
    B -->|CRITICAL| C[Immediate patch]
    B -->|HIGH| D[Patch within 7 days]
    B -->|MEDIUM| E[Patch within 30 days]
    B -->|LOW| F[Next maintenance window]
    C --> G[Create patched image]
    D --> G
    E --> G
    G --> H[Sign & SBOM]
    H --> I[Validation Pipeline]
    I --> J[Rolling Update]
```

**Immutable Infrastructure**:
- Nodes ne sont JAMAIS patchés in-place
- Images de base rebuilded avec patches
- Rolling upgrade avec nouveau node pool
- Old nodes drainés puis détruits

**Commandes**:
```bash
# Scan image pour vulnérabilités
trivy image --severity CRITICAL,HIGH registry.example.com/ml/inference:v1.2.3

# Scan cluster nodes
kubectl apply -f vulnerability-management/scanners/trivy-operator.yaml

# Check vulnérabilités actives
kubectl get vulnerabilityreports -A

# Rolling upgrade nodes
kubectl drain node-1 --ignore-daemonsets
kubectl delete node node-1
# New node auto-provisionné avec image patchée
```

**Fichiers**:
- `vulnerability-management/scanners/trivy-config.yaml`
- `vulnerability-management/patches/rolling-upgrade.sh`

## 5. Tests et CI/CD Avancés

### Tests CI (Pre-merge)

- **Unit tests**: pytest, jest
- **Static Code Analysis (SCA)**: Bandit, ESLint, Semgrep
- **SAST**: SonarQube, Checkmarx
- **Secret scanning**: Gitleaks, TruffleHog
- **License compliance**: FOSSA

### CD Gates (Pre-production)

1. **Automated tests pass** ✅
2. **SBOM generated & signed** ✅
3. **No CRITICAL vulnerabilities** ✅
4. **Manual approval required** ⏸️
5. **Canary deployment** 🚦
6. **Smoke tests pass** ✅

### Red Team / Purple Team Tests

**Fréquence**: Trimestrielle (Q1, Q2, Q3, Q4)

**Scenarios testés**:
- Model poisoning attacks
- Container escape attempts
- Network policy bypass
- Privilege escalation
- Supply chain attacks (compromised dependencies)
- OT protocol manipulation (MQTT, OPC-UA)

**Livrables**:
- Rapport de vulnérabilités
- Playbooks d'incident
- Recommandations remediation

**Fichiers**:
- `tests/security/security-test-suite.yaml`
- `tests/red-team/attack-scenarios/`

## 6. Runbooks & Playbooks

### RTO/RPO

**Recovery Time Objective (RTO)**: 15 minutes  
**Recovery Point Objective (RPO)**: 5 minutes

| Component | RTO | RPO | Backup Frequency |
|-----------|-----|-----|------------------|
| ML Models | 5 min | 0 (immutable) | N/A |
| MLflow Registry | 15 min | 5 min | Continuous replication |
| Training data | 1h | 15 min | Hourly snapshots |
| Metrics/Logs | 30 min | 15 min | Continuous streaming |

### Incident Response Playbooks

**Playbooks disponibles**:
1. **Model Rollback** (`incident-response/playbooks/model-rollback.yaml`)
2. **OT Device Compromise** (`runbooks/ot-incidents/device-compromise.md`)
3. **Data Breach** (`runbooks/data-breach/breach-response.md`)
4. **Ransomware** (`runbooks/security-incidents/ransomware.md`)
5. **DDoS Attack** (`runbooks/availability/ddos-mitigation.md`)

**Exemple - Model Rollback**:
```bash
# Trigger automatique si accuracy < 70%
# Ou manuel:
kubectl apply -f incident-response/playbooks/model-rollback.yaml

# Actions automatiques:
# 1. Alert PagerDuty oncall
# 2. Rollback deployment to previous-stable
# 3. Quarantine current model in MLflow
# 4. Run validation on rollback
# 5. Update monitoring dashboard
# 6. Create incident report
```

**Fichiers**:
- `runbooks/rto-rpo/recovery-procedures.md`
- `incident-response/playbooks/*.yaml`

## 7. KPIs & Metrics de Sécurité

### MTTD/MTTR

**Mean Time To Detect (MTTD)**:
- Target: < 5 minutes
- Mesure: `incident_detection_time_seconds`
- Dashboard: Grafana "Observability Correlation"

**Mean Time To Respond/Resolve (MTTR)**:
- Target: < 15 minutes
- Mesure: `incident_resolution_time_seconds`
- Dashboard: Grafana "Incident Response"

**Prometheus queries**:
```promql
# MTTD
avg(incident_detection_time_seconds)

# MTTR
avg(incident_resolution_time_seconds)

# P95 detection time
histogram_quantile(0.95, incident_detection_time_seconds_bucket)
```

### SBOM & Signature Coverage

**Métriques**:
- `sbom_coverage_percent`: Pourcentage d'images avec SBOM
- `signature_coverage_percent`: Pourcentage d'images signées
- `sbom_verification_failures`: Échecs de vérification SBOM

**Target**: 100% en production

**Query**:
```promql
# SBOM coverage
sum(images_with_sbom) / sum(total_images) * 100

# Signature coverage
sum(images_signed) / sum(total_images_production) * 100
```

### NetworkPolicy Violations

**Métriques**:
- `networkpolicy_violations_total`: Total violations bloquées
- `networkpolicy_violations_by_namespace`: Par namespace
- `networkpolicy_violations_by_source`: Par source IP/pod

**Dashboard**: Kibana "Network Security"

**Alertes**:
- > 10 violations/hour → Warning
- > 50 violations/hour → Critical investigation

**Query**:
```bash
# Elasticsearch query
GET /filebeat-*/_search
{
  "query": {
    "bool": {
      "must": [
        {"match": {"event.type": "networkpolicy_violation"}},
        {"range": {"@timestamp": {"gte": "now-1h"}}}
      ]
    }
  },
  "aggs": {
    "by_namespace": {
      "terms": {"field": "kubernetes.namespace"}
    }
  }
}
```

### Model Drift Rate

**Métriques**:
- `model_drift_score`: Score de drift (0-1)
- `model_drift_alerts_total`: Total alertes drift
- `model_drift_rate`: Alertes par 1000 inférences

**Target**: < 1 alert / 1000 inferences

**Formula**:
```
drift_rate = (drift_alerts_count / total_inferences) * 1000
```

**Prometheus**:
```promql
# Drift rate
(rate(model_drift_alerts_total[1h]) / rate(model_inference_total[1h])) * 1000

# Drift score threshold
model_drift_score > 0.2
```

### Node Compliance

**Métriques**:
- `kube_bench_score`: Score CIS Kubernetes Benchmark
- `nodes_compliant_percent`: % noeuds conformes
- `nodes_patch_level`: Niveau de patch

**Target**: 
- kube-bench score > 90
- 100% nodes compliant
- Patch level < 7 days old

**Commands**:
```bash
# Run kube-bench
kubectl apply -f https://raw.githubusercontent.com/aquasecurity/kube-bench/main/job.yaml

# Check results
kubectl logs job/kube-bench

# Get compliance score
kubectl get configmap kube-bench-results -o jsonpath='{.data.score}'
```

### Security Dashboard (Grafana)

**Panels**:
1. **MTTD/MTTR** - Time series
2. **SBOM Coverage** - Gauge (target 100%)
3. **Signature Coverage** - Gauge (target 100%)
4. **NetworkPolicy Violations** - Heat map
5. **Drift Rate** - Line graph
6. **Node Compliance** - Table
7. **Vulnerability Count** - Bar chart (by severity)
8. **Incident Timeline** - Timeline

**Access**:
```bash
kubectl port-forward svc/grafana 3000:3000 -n observability
# Navigate to http://localhost:3000/d/security-overview
```

## 8. Conformité Réglementaire

### Mapping Contrôles → Exigences

| Contrôle | RGPD | IEC-62443 | NIS2 | SLSA |
|----------|------|-----------|------|------|
| SBOM | - | SR 1.13 | Art 21 | L1 |
| Image signing | - | SR 1.13 | Art 21 | L2 |
| Admission control | - | SR 3.4 | Art 21 | - |
| SIEM | Art 33 | SR 2.1 | Art 23 | - |
| Encryption at-rest | Art 32 | SR 4.1 | Art 21 | - |
| Encryption in-transit | Art 32 | SR 4.2 | Art 21 | - |
| Access control | Art 32 | SR 1.1 | Art 21 | - |
| Audit logging | Art 30 | SR 2.8 | Art 23 | L1 |
| Incident response | Art 33 | SR 2.12 | Art 23 | - |
| Network segmentation | Art 32 | SR 3.8 | Art 21 | - |

**Documentation**:
- `compliance/rgpd-mapping.md`
- `compliance/iec62443-checklist.md`
- `compliance/nis2-compliance.md`

## Références

- [CycloneDX Specification](https://cyclonedx.org/specification/overview/)
- [SLSA Framework](https://slsa.dev/)
- [OPA Gatekeeper](https://open-policy-agent.github.io/gatekeeper/)
- [OpenTelemetry](https://opentelemetry.io/)
- [NIST Cybersecurity Framework](https://www.nist.gov/cyberframework)
- [IEC 62443 Standard](https://www.isa.org/standards-and-publications/isa-standards/isa-iec-62443-series-of-standards)

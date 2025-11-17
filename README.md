# Industry 4.0 ML Platform
## Secteur Manufacturier - AI/ML Workflows & Maintenance Prédictive

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Kubernetes](https://img.shields.io/badge/kubernetes-v1.28-blue.svg)](https://kubernetes.io/)
[![Security](https://img.shields.io/badge/security-hardened-green.svg)](./docs/SECURITY.md)

Plateforme sécurisée d'IA/ML pour l'industrie manufacturière avec isolation des clusters d'entraînement et de production, signature de modèles, détection de poisoning, et workflows de maintenance prédictive.

## 📋 Table des Matières

- [Vue d'Architecture](#vue-darchitecture)
- [Composants Principaux](#composants-principaux)
- [Contrôles de Sécurité](#contrôles-de-sécurité)
- [Installation](#installation)
- [Phases de Déploiement](#phases-de-déploiement)
- [Checklist de Validation](#checklist-de-validation)

## 🏗️ Vue d'Architecture

### Architecture Logique

```
┌─────────────────────────────────────────────────────────────────┐
│                        EDGE ZONE                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │ IoT Devices  │→→│ MQTT Gateway │→→│  OPC-UA GW   │         │
│  │   Sensors    │  │   (k3s)      │  │   (k3s)      │         │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
└────────────────────────┬────────────────────────────────────────┘
                         │ Rate Limited (100 RPS)
                         ↓
┌─────────────────────────────────────────────────────────────────┐
│                    AGGREGATION ZONE                             │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Kafka Cluster (Encrypted)  →  Data Lake (AES-256-GCM)  │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────┬────────────────────────────────────────────┬───────────┘
         │                                            │
         ↓ (Read-Only Access)                        │
┌────────────────────────┐                           │
│  TRAINING CLUSTER      │                           │
│  (Isolated)            │                           │
│  ┌──────────────────┐  │                           │
│  │ ML Training Jobs │  │                           │
│  │   GPU Nodes      │  │                           │
│  │   RBAC Strict    │  │                           ↓
│  └──────────────────┘  │                  ┌────────────────────┐
│         │              │                  │ PRODUCTION CLUSTER │
│         ↓              │                  │   (Inference)      │
│  ┌──────────────────┐  │                  │ ┌────────────────┐ │
│  │  Model Registry  │  │                  │ │ ML Inference   │ │
│  │    (MLflow)      │──┼──Signed Models──→│ │  GPU/TPU Nodes│ │
│  │ Validation Gate  │  │  (Cosign)        │ │  Priority: MAX│ │
│  └──────────────────┘  │                  │ └────────────────┘ │
└────────────────────────┘                  └────────────────────┘
         ↑                                            │
         │                                            ↓
         └──────────────────────────────────────────────
                    Monitoring & Drift Detection
```

### Zones de Sécurité

1. **Edge Zone**: k3s léger, rate limiting, ingestion IoT
2. **Aggregation Zone**: Kafka chiffré, data lake sécurisé
3. **Training Cluster**: Isolé, accès restreint, GPU nodes
4. **Production Cluster**: Haute disponibilité, GPU, priorité critique
5. **Model Registry**: Signature obligatoire, validation pipeline

## 🔧 Composants Principaux

### Edge Ingestion
- **MQTT Gateway**: Eclipse Mosquitto avec TLS, rate limiting (100 RPS)
- **OPC-UA Gateway**: Protocole industriel avec SignAndEncrypt
- **k3s**: Kubernetes léger pour edge devices
- **Network Policies**: Default deny, ingress filtré

### Data Pipeline
- **Kafka**: 3-node cluster, SSL/TLS, data streaming
- **Data Lake**: S3-compatible (MinIO), chiffrement AES-256-GCM
- **ETL Jobs**: Transformation et nettoyage des données IoT

### ML Training (Isolated)
- **GPU Nodes**: Taints/tolerations pour isolation
- **RBAC**: Accès restreint aux ML engineers
- **Network Policies**: DENY vers production, lecture seule data lake
- **Resource Quotas**: CPU: 500, Memory: 2Ti, GPU: 20

### ML Production (Inference)
- **GPU Nodes**: NVIDIA Tesla T4/V100
- **Priority Class**: 10000 (critique)
- **HPA**: Min 5, Max 20 replicas
- **Network Policies**: Ingress public, egress limité
- **Resource Quotas**: CPU: 400, Memory: 1Ti, GPU: 30

### Model Security
- **Cosign/Sigstore**: Signature cryptographique des modèles
- **Validation Pipeline**: 
  - Vérification signature
  - Détection poisoning (activation clustering)
  - Performance validation (accuracy ≥ 85%, latency ≤ 100ms)
  - Drift detection (KS test, KL divergence)
  - Fairness checks
- **Approval Gate**: Validation humaine obligatoire
- **MLflow Registry**: Provenance tracking, versioning

### Monitoring
- **Drift Detection**: Hourly checks, statistical tests
- **Prometheus**: Métriques temps réel
- **Alerting**: Slack, PagerDuty, Email
- **Dashboards**: Grafana pour visualisation

### Incident Response
- **Automated Rollback**: En cas de dégradation de performance
- **Model Quarantine**: Isolation automatique des modèles suspects
- **Playbooks**: Procédures documentées pour chaque scénario

## 🔒 Contrôles de Sécurité

### Isolation Training ↔ Production
- ✅ Clusters physiquement/logiquement séparés
- ✅ Namespaces distincts avec labels de zone
- ✅ Network Policies: DENY all traffic entre zones
- ✅ RBAC: Rôles séparés, pas d'accès croisé

### Model Security
- ✅ Signature obligatoire (Cosign ECDSA-P256)
- ✅ Hash SHA256 vérifié avant déploiement
- ✅ Provenance tracking (commit, timestamp, builder)
- ✅ Tests de poisoning (activation clustering)
- ✅ Validation pipeline avec gates d'approbation

### Data Security
- ✅ Encryption at-rest: AES-256-GCM
- ✅ Encryption in-transit: TLS 1.3
- ✅ Data access audit logging (90 days retention)
- ✅ Differential privacy pour données sensibles

### DDoS Protection
- ✅ Edge rate limiting: 100 RPS per IP
- ✅ ModSecurity WAF rules
- ✅ Conservative HPA (max 10 replicas edge, 20 inference)
- ✅ Connection limits, timeouts
- ✅ Bandwidth policing

### Runtime Monitoring
- ✅ Model drift detection (hourly)
- ✅ Latency monitoring (<100ms p95)
- ✅ Error rate alerting (>5% triggers investigation)
- ✅ Resource usage tracking

## 📦 Installation

### Prérequis

```bash
# Outils requis
- kubectl >= 1.28
- Helm >= 3.12
- Docker >= 24.0
- Python >= 3.11
- Cosign >= 2.0

# Clusters Kubernetes
- Training cluster (GPU nodes)
- Production cluster (GPU nodes)
- Edge cluster (k3s)
```

### Clone Repository

```bash
git clone https://github.com/bandidood/industrie4.0-ml-platform.git
cd industrie4.0-ml-platform
```

### Configuration

```bash
# Configurer les contexts Kubernetes
kubectl config use-context training-cluster
kubectl config use-context production-cluster
kubectl config use-context edge-cluster

# Variables d'environnement
export MLFLOW_URI="https://mlflow.example.com"
export KAFKA_BROKERS="kafka-0.data-pipeline:9092"
export REGISTRY_URL="registry.example.com"
```

## 🚀 Phases de Déploiement

### Phase 0 — Cartographie IoT/Edge

```bash
./deployment-phases/phase-0-edge-mapping.sh
```

- [ ] Inventaire des devices IoT
- [ ] Configuration des gateways MQTT/OPC-UA
- [ ] Tests de connectivité
- [ ] Mise en place rate limiting

### Phase 1 — Isolation Clusters

```bash
./deployment-phases/phase-1-cluster-isolation.sh
```

- [ ] Déploiement namespaces (ml-training, ml-inference)
- [ ] Configuration RBAC stricte
- [ ] Network Policies default deny
- [ ] Resource Quotas

### Phase 2 — Model Security Pipeline

```bash
./deployment-phases/phase-2-model-security.sh
```

- [ ] Installation Cosign
- [ ] Génération clés signing
- [ ] Configuration MLflow Registry
- [ ] Setup validation pipeline
- [ ] Tests de signing/verification

### Phase 3 — Production Deployment

```bash
./deployment-phases/phase-3-production.sh
```

- [ ] Déploiement inference cluster
- [ ] Configuration GPU nodes (taints/tolerations)
- [ ] Setup HPA avec limites conservatrices
- [ ] DDoS protections activées
- [ ] Drift detection enabled

### Phase 4 — Incident Response

```bash
./deployment-phases/phase-4-incident-response.sh
```

- [ ] Playbooks automated rollback
- [ ] Quarantine procedures
- [ ] Monitoring dashboards
- [ ] Alerting configuration
- [ ] Exercices de simulation

## ✅ Checklist de Validation

### Sécurité

- [ ] Training and inference clusters physically/logically isolated
- [ ] Model provenance & signing enforced (Cosign)
- [ ] Poisoning detection active (activation clustering)
- [ ] Network Policies: default deny + explicit allow rules
- [ ] RBAC: minimal permissions, separation of duties
- [ ] Encryption: at-rest (AES-256) + in-transit (TLS 1.3)
- [ ] Audit logging enabled (90 days retention)

### Performance

- [ ] Resource quotas configured (CPU, Memory, GPU)
- [ ] Pod priorities set (production=10000, training=500)
- [ ] HPA with conservative limits (5-20 replicas)
- [ ] Latency < 100ms p95
- [ ] Model accuracy ≥ 85%

### Resilience

- [ ] Edge rate limiting active (100 RPS)
- [ ] DDoS scrubbing capabilities ready
- [ ] Automated rollback procedures tested
- [ ] Drift detection monitoring (hourly)
- [ ] Multi-replica deployments (min 3 pods)
- [ ] PodDisruptionBudget configured

### Observability

- [ ] Prometheus metrics collection
- [ ] Grafana dashboards deployed
- [ ] Alerting channels configured (Slack, PagerDuty)
- [ ] Drift detection dashboards
- [ ] Model performance tracking

## 📚 Documentation Supplémentaire

### Architecture & Sécurité
- [Security Controls](./docs/SECURITY-CONTROLS.md) - **Contrôles transverses complets**
- [Security Architecture](./docs/SECURITY.md)
- [Deployment Guide](./docs/DEPLOYMENT.md)
- [Operations Runbook](./docs/OPERATIONS.md)
- [WARP.md](./WARP.md) - Guide opérationnel Warp AI
- [INDEX.md](./INDEX.md) - Index complet du projet

### Supply Chain Security
- [SBOM Configuration](./sbom/sbom-config.yaml) - CycloneDX 1.5
- [Gatekeeper Policies](./governance/gatekeeper/policies.yaml) - OPA admission control
- [SLSA Documentation](./governance/slsa/README.md) - SLSA Level 2 ✅

### Observabilité
- [Observability Stack](./observability/correlation/observability-stack.yaml) - SIEM + Jaeger + Prometheus
- [Drift Detection](./monitoring/drift-detection/drift-monitor.yaml)
- [PagerDuty Integration](./observability/correlation/observability-stack.yaml#L406)

### Incident Response
- [Incident Response Playbooks](./incident-response/README.md)
- [Model Rollback](./incident-response/playbooks/model-rollback.yaml)
- [Model Validation Pipeline](./pipelines/model-validation/README.md)

## 🤝 Contributing

Voir [CONTRIBUTING.md](./CONTRIBUTING.md) pour les guidelines de contribution.

## 📝 License

MIT License - voir [LICENSE](./LICENSE) pour détails.

## 📧 Contact

- **Équipe ML**: ml-team@example.com
- **Sécurité**: security@example.com
- **Ops**: ops@example.com

---

**⚠️ IMPORTANT**: Ce système traite des workloads critiques de production. Toute modification doit suivre le processus de change management et être validée par l'équipe sécurité.

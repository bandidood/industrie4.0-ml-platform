# Industry 4.0 ML Platform - Setup Local

## 🚀 Démarrage Rapide en Local (Docker Compose)

### Prérequis

**Obligatoire**:
- Docker Desktop >= 24.0 (avec WSL2 sur Windows)
- Docker Compose >= 2.20
- 8 GB RAM minimum disponible pour Docker
- 20 GB d'espace disque

**Optionnel** (pour Kubernetes local):
- minikube >= 1.32
- kubectl >= 1.28
- 16 GB RAM recommandé

### Installation Docker Desktop

**Windows**:
```powershell
# Via winget
winget install Docker.DockerDesktop

# Ou télécharger: https://www.docker.com/products/docker-desktop
```

**Vérification**:
```bash
docker --version
docker-compose --version
```

## 📦 Option 1: Docker Compose (Recommandé pour débuter)

### Étape 1: Créer les fichiers de configuration

```bash
# Créer le dossier monitoring
mkdir -p monitoring edge-simulator observability

# Créer la config Prometheus
cat > monitoring/prometheus.yml <<EOF
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']
  
  - job_name: 'mlflow'
    static_configs:
      - targets: ['mlflow:5000']
  
  - job_name: 'kafka'
    static_configs:
      - targets: ['kafka:9092']
EOF

# Créer la config Grafana datasources
cat > monitoring/grafana-datasources.yml <<EOF
apiVersion: 1

datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
  
  - name: Elasticsearch
    type: elasticsearch
    access: proxy
    url: http://elasticsearch:9200
    database: "filebeat-*"
    jsonData:
      timeField: "@timestamp"
  
  - name: Jaeger
    type: jaeger
    access: proxy
    url: http://jaeger:16686
EOF

# Créer la config MQTT
cat > edge-simulator/mosquitto.conf <<EOF
listener 1883
allow_anonymous true
EOF

# Créer la config OpenTelemetry Collector
cat > observability/otel-collector-config.yml <<EOF
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

processors:
  batch:
    timeout: 10s

exporters:
  elasticsearch:
    endpoints: ["http://elasticsearch:9200"]
    logs_index: "otel-logs"
  
  jaeger:
    endpoint: jaeger:14250
    tls:
      insecure: true
  
  prometheus:
    endpoint: "0.0.0.0:8889"

service:
  pipelines:
    logs:
      receivers: [otlp]
      processors: [batch]
      exporters: [elasticsearch]
    
    traces:
      receivers: [otlp]
      processors: [batch]
      exporters: [jaeger]
    
    metrics:
      receivers: [otlp]
      processors: [batch]
      exporters: [prometheus]
EOF
```

### Étape 2: Démarrer la stack

```bash
# Démarrer tous les services
docker-compose up -d

# Vérifier que tout est démarré
docker-compose ps

# Voir les logs
docker-compose logs -f
```

### Étape 3: Accéder aux UIs

Attendre ~2 minutes que tout démarre, puis:

| Service | URL | Credentials |
|---------|-----|-------------|
| **Grafana** (Dashboards) | http://localhost:3000 | admin / admin |
| **Kibana** (SIEM) | http://localhost:5601 | - |
| **Prometheus** (Metrics) | http://localhost:9090 | - |
| **Jaeger** (Tracing) | http://localhost:16686 | - |
| **MLflow** (Model Registry) | http://localhost:5000 | - |
| **Elasticsearch** (API) | http://localhost:9200 | - |

### Étape 4: Test de la stack

```bash
# Tester Elasticsearch
curl http://localhost:9200/_cluster/health?pretty

# Tester Prometheus
curl http://localhost:9090/api/v1/status/config

# Tester MLflow
curl http://localhost:5000/health

# Tester Kafka (nécessite kafka-console-producer installé)
docker exec -it $(docker ps -qf "name=kafka") \
  kafka-topics --list --bootstrap-server localhost:9092

# Envoyer un message MQTT de test
docker run --rm --network=industrie40-ml-platform_platform \
  efrecon/mqtt-client pub -h mosquitto -t "test/topic" -m "Hello World"
```

### Étape 5: Simuler des données IoT

```bash
# Créer un script de simulation Python
cat > simulate_iot_data.py <<'EOF'
#!/usr/bin/env python3
import time
import random
import json
import paho.mqtt.client as mqtt

# Connexion MQTT
client = mqtt.Client()
client.connect("localhost", 1883, 60)

print("Simulation IoT démarrée...")

while True:
    # Générer des données de capteurs
    data = {
        "device_id": f"sensor-{random.randint(1, 10)}",
        "temperature": round(random.uniform(20.0, 30.0), 2),
        "pressure": round(random.uniform(1000.0, 1050.0), 2),
        "vibration": round(random.uniform(0.0, 5.0), 2),
        "timestamp": time.time()
    }
    
    # Publier sur MQTT
    client.publish("iot/sensors/data", json.dumps(data))
    print(f"📡 Sent: {data}")
    
    time.sleep(2)
EOF

# Installer paho-mqtt si nécessaire
pip install paho-mqtt

# Lancer la simulation
python simulate_iot_data.py
```

### Étape 6: Tester la corrélation Observabilité

```bash
# 1. Créer un trace dans Jaeger (via OpenTelemetry)
curl -X POST http://localhost:4318/v1/traces \
  -H "Content-Type: application/json" \
  -d '{
    "resourceSpans": [{
      "resource": {
        "attributes": [{
          "key": "service.name",
          "value": {"stringValue": "ml-inference-local"}
        }]
      },
      "scopeSpans": [{
        "spans": [{
          "traceId": "0123456789abcdef0123456789abcdef",
          "spanId": "0123456789abcdef",
          "name": "predict",
          "kind": 1,
          "startTimeUnixNano": "'$(date +%s%N)'",
          "endTimeUnixNano": "'$(date +%s%N)'",
          "attributes": [{
            "key": "model.version",
            "value": {"stringValue": "v1.0.0"}
          }]
        }]
      }]
    }]
  }'

# 2. Envoyer des logs corrélés
curl -X POST http://localhost:4318/v1/logs \
  -H "Content-Type: application/json" \
  -d '{
    "resourceLogs": [{
      "resource": {
        "attributes": [{
          "key": "service.name",
          "value": {"stringValue": "ml-inference-local"}
        }]
      },
      "scopeLogs": [{
        "logRecords": [{
          "timeUnixNano": "'$(date +%s%N)'",
          "severityText": "INFO",
          "body": {
            "stringValue": "Model prediction completed"
          },
          "traceId": "0123456789abcdef0123456789abcdef",
          "spanId": "0123456789abcdef"
        }]
      }]
    }]
  }'

# 3. Vérifier dans Jaeger
# Ouvrir: http://localhost:16686
# Chercher service: ml-inference-local

# 4. Vérifier les logs dans Elasticsearch
curl "http://localhost:9200/otel-logs/_search?pretty" \
  -H "Content-Type: application/json" \
  -d '{"query": {"match": {"trace_id": "0123456789abcdef0123456789abcdef"}}}'
```

## 🎛️ Commandes Utiles

### Gestion Docker Compose

```bash
# Démarrer tous les services
docker-compose up -d

# Arrêter tous les services
docker-compose down

# Voir les logs
docker-compose logs -f [service_name]

# Redémarrer un service
docker-compose restart [service_name]

# Voir les ressources utilisées
docker stats

# Nettoyer tout (⚠️ perte de données)
docker-compose down -v
```

### Debug

```bash
# Vérifier les services en erreur
docker-compose ps

# Logs d'un service spécifique
docker-compose logs -f elasticsearch
docker-compose logs -f mlflow
docker-compose logs -f kafka

# Inspecter un container
docker inspect $(docker ps -qf "name=elasticsearch")

# Entrer dans un container
docker exec -it $(docker ps -qf "name=mlflow") /bin/bash
```

### Performance Monitoring

```bash
# Voir la consommation mémoire/CPU
docker stats --no-stream

# Logs système Docker
docker system df
docker system events

# Nettoyer les images/volumes non utilisés
docker system prune -a --volumes
```

## 🐛 Troubleshooting

### Elasticsearch ne démarre pas

```bash
# Augmenter vm.max_map_count (Linux/WSL2)
wsl -d docker-desktop
sysctl -w vm.max_map_count=262144

# Ou dans WSL2 (permanent)
echo "vm.max_map_count=262144" | sudo tee -a /etc/sysctl.conf
sudo sysctl -p
```

### Manque de mémoire

```bash
# Réduire la RAM Elasticsearch dans docker-compose.yml
# Changer ES_JAVA_OPTS=-Xms512m -Xmx512m
# à ES_JAVA_OPTS=-Xms256m -Xmx256m

# Ou lancer seulement les services essentiels
docker-compose up -d elasticsearch kibana prometheus grafana mlflow
```

### Kafka ne se connecte pas

```bash
# Vérifier Zookeeper
docker-compose logs zookeeper

# Recréer Kafka
docker-compose rm -f kafka
docker-compose up -d kafka
```

### Port déjà utilisé

```bash
# Trouver le processus qui utilise le port
netstat -ano | findstr :3000  # Windows
lsof -i :3000                  # Linux/Mac

# Changer le port dans docker-compose.yml
# Par exemple: "3001:3000" au lieu de "3000:3000"
```

## ☸️ Option 2: Minikube (Kubernetes local)

### Installation minikube

```bash
# Windows (via winget)
winget install Kubernetes.minikube

# Ou via chocolatey
choco install minikube

# Vérifier
minikube version
```

### Démarrer minikube

```bash
# Démarrer avec plus de ressources
minikube start --cpus=4 --memory=8192 --disk-size=20g

# Vérifier
kubectl cluster-info
kubectl get nodes

# Activer addons utiles
minikube addons enable metrics-server
minikube addons enable dashboard
minikube addons enable ingress
```

### Déployer sur minikube

```bash
# Créer les namespaces
kubectl create namespace ml-training
kubectl create namespace ml-inference
kubectl create namespace model-registry
kubectl create namespace observability

# Appliquer les manifests (version simplifiée pour local)
# Note: Les manifests complets nécessitent des ajustements pour local

# Accéder au dashboard
minikube dashboard
```

### Arrêter minikube

```bash
# Pause (garde les données)
minikube pause

# Stop (garde les données)
minikube stop

# Delete (supprime tout)
minikube delete
```

## 📊 Configuration Minimale vs Complète

### Minimale (4-6 GB RAM)
```bash
docker-compose up -d \
  elasticsearch \
  kibana \
  prometheus \
  grafana \
  mlflow
```

### Standard (8 GB RAM) - Recommandé
```bash
docker-compose up -d
```

### Complète (16 GB RAM) - Avec Kubernetes
```bash
# Docker Compose pour observability
docker-compose up -d

# Minikube pour workloads ML
minikube start --cpus=4 --memory=8192
```

## 🎓 Tutoriels Pratiques

### 1. Enregistrer un modèle dans MLflow

```python
import mlflow
from sklearn.ensemble import RandomForestClassifier
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split

# Configuration MLflow
mlflow.set_tracking_uri("http://localhost:5000")
mlflow.set_experiment("local-test")

# Données de test
X, y = make_classification(n_samples=1000, n_features=20)
X_train, X_test, y_train, y_test = train_test_split(X, y)

# Entraînement
with mlflow.start_run():
    model = RandomForestClassifier()
    model.fit(X_train, y_train)
    
    accuracy = model.score(X_test, y_test)
    
    # Log params et metrics
    mlflow.log_param("n_estimators", 100)
    mlflow.log_metric("accuracy", accuracy)
    
    # Log model
    mlflow.sklearn.log_model(model, "model")
    
    print(f"✅ Model logged with accuracy: {accuracy}")
```

### 2. Query Elasticsearch

```bash
# Créer un index de test
curl -X PUT "http://localhost:9200/test-index" \
  -H "Content-Type: application/json" \
  -d '{"settings": {"number_of_shards": 1}}'

# Insérer un document
curl -X POST "http://localhost:9200/test-index/_doc" \
  -H "Content-Type: application/json" \
  -d '{"message": "Test log", "level": "INFO"}'

# Rechercher
curl "http://localhost:9200/test-index/_search?pretty"
```

### 3. Créer un Dashboard Grafana

1. Ouvrir http://localhost:3000
2. Login: admin / admin
3. Configuration → Data Sources → Add Prometheus
4. Create → Dashboard
5. Add Panel → Prometheus query: `up`
6. Save dashboard

## 📖 Documentation Locale

Une fois les services démarrés:

- **Grafana**: http://localhost:3000/docs
- **Prometheus**: http://localhost:9090/graph
- **Elasticsearch**: http://localhost:9200/_cat/indices?v
- **MLflow**: http://localhost:5000/#/experiments

## 🚀 Next Steps

Après avoir testé en local:

1. **Lire WARP.md** pour les commandes avancées
2. **Consulter docs/SECURITY-CONTROLS.md** pour la sécurité
3. **Voir INDEX.md** pour naviguer dans le projet
4. **Tester les deployment phases** sur minikube

## 💡 Tips

- **Performance**: Allouer au moins 8 GB RAM à Docker Desktop
- **Windows**: Utiliser WSL2 pour de meilleures performances
- **Logs**: `docker-compose logs -f` pour debug
- **Cleanup**: `docker-compose down -v` pour reset complet
- **Backup**: Les données sont dans des volumes Docker nommés

## 🆘 Besoin d'aide?

1. Vérifier `docker-compose logs [service]`
2. Consulter la section Troubleshooting
3. Redémarrer avec `docker-compose restart`
4. Reset complet: `docker-compose down -v && docker-compose up -d`

---

**Status**: ✅ Ready pour développement local  
**Dernière mise à jour**: 2024-11-16

# 🎯 LANCE ÇA MAINTENANT!

## TL;DR - 30 Secondes

```bash
# 1. Lance le script
./start-local.sh

# 2. Attends 2-3 minutes ⏰

# 3. Ouvre Grafana
http://localhost:3000
# Login: admin / admin
```

**C'est tout!** 🎉

---

## Ce Qui Va Démarrer

Tu auras **11 services** qui tournent en local:

1. **Elasticsearch** - SIEM / Logs (http://localhost:9200)
2. **Kibana** - Interface SIEM (http://localhost:5601)
3. **Prometheus** - Métriques (http://localhost:9090)
4. **Grafana** - Dashboards (http://localhost:3000)
5. **Jaeger** - Distributed Tracing (http://localhost:16686)
6. **MLflow** - Model Registry (http://localhost:5000)
7. **Kafka** - Data Pipeline (localhost:9092)
8. **Zookeeper** - Kafka dependency (localhost:2181)
9. **Mosquitto** - MQTT Broker (localhost:1883)
10. **Redis** - Cache (localhost:6379)
11. **OpenTelemetry Collector** - Telemetry (localhost:4317-4318)

**RAM nécessaire**: ~6-8 GB  
**Espace disque**: ~10-15 GB

---

## Check Rapide

Une fois lancé, teste:

```bash
# Elasticsearch OK?
curl http://localhost:9200/_cluster/health?pretty

# MLflow OK?
curl http://localhost:5000/health

# Voir ce qui tourne
docker-compose ps

# Voir les logs en temps réel
docker-compose logs -f
```

---

## Commandes Essentielles

```bash
# ▶️ Démarrer
./start-local.sh

# ⏸️ Arrêter (garde les données)
docker-compose down

# 🗑️ Tout nettoyer (supprime les données)
docker-compose down -v

# 🔄 Redémarrer un service
docker-compose restart elasticsearch

# 📊 Voir les ressources
docker stats

# 📝 Voir les logs
docker-compose logs -f [service_name]
```

---

## Premiers Tests à Faire

### 1. MLflow - Enregistrer un modèle

```python
# Créer un fichier test_mlflow.py
import mlflow
from sklearn.ensemble import RandomForestClassifier
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split

mlflow.set_tracking_uri("http://localhost:5000")
mlflow.set_experiment("demo")

X, y = make_classification(n_samples=1000, n_features=20)
X_train, X_test, y_train, y_test = train_test_split(X, y)

with mlflow.start_run():
    model = RandomForestClassifier(n_estimators=100)
    model.fit(X_train, y_train)
    accuracy = model.score(X_test, y_test)
    
    mlflow.log_param("n_estimators", 100)
    mlflow.log_metric("accuracy", accuracy)
    mlflow.sklearn.log_model(model, "model")
    
    print(f"✅ Model saved! Accuracy: {accuracy:.2f}")
```

```bash
# Installer sklearn et mlflow
pip install scikit-learn mlflow

# Lancer
python test_mlflow.py

# Voir dans MLflow UI
# http://localhost:5000
```

### 2. Elasticsearch - Créer un index

```bash
# Créer un index
curl -X PUT "http://localhost:9200/test" \
  -H "Content-Type: application/json" \
  -d '{"settings": {"number_of_shards": 1}}'

# Ajouter un document
curl -X POST "http://localhost:9200/test/_doc" \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello from local!", "timestamp": "'$(date -Iseconds)'"}'

# Rechercher
curl "http://localhost:9200/test/_search?pretty"
```

### 3. MQTT - Simuler IoT

```bash
# Installer paho-mqtt
pip install paho-mqtt

# Créer simulate_iot.py
cat > simulate_iot.py <<'EOF'
import paho.mqtt.client as mqtt
import json, time, random

client = mqtt.Client()
client.connect("localhost", 1883, 60)

for i in range(10):
    data = {
        "sensor": f"temp-{random.randint(1,5)}",
        "value": round(random.uniform(20, 30), 2),
        "timestamp": time.time()
    }
    client.publish("sensors/temperature", json.dumps(data))
    print(f"📡 Sent: {data}")
    time.sleep(1)

client.disconnect()
EOF

# Lancer
python simulate_iot.py
```

### 4. Grafana - Créer un Dashboard

1. Ouvrir http://localhost:3000
2. Login: `admin` / `admin`
3. Aller dans **Dashboards** → **New Dashboard**
4. **Add visualization**
5. Choisir **Prometheus** comme datasource
6. Query: `up`
7. **Save**

---

## Configuration RAM

### Si tu as 4-6 GB:
```bash
docker-compose up -d elasticsearch kibana grafana prometheus mlflow
```

### Si tu as 8+ GB:
```bash
docker-compose up -d  # Tous les services
```

### Si tu as 16+ GB:
Tu peux aussi lancer minikube en parallèle!

---

## Problèmes Courants

### Port déjà utilisé
```bash
# Voir qui utilise le port 3000
netstat -ano | findstr :3000

# Changer le port dans docker-compose.yml
# Ligne 47: "3001:3000" au lieu de "3000:3000"
```

### Elasticsearch ne démarre pas
```bash
# Dans WSL2
wsl -d docker-desktop
sysctl -w vm.max_map_count=262144
```

### Manque de RAM
```bash
# Éditer docker-compose.yml
# Ligne 10: Changer -Xms512m -Xmx512m
#          en -Xms256m -Xmx256m
```

---

## 📚 Documentation Complète

Une fois que ça tourne:
1. **QUICKSTART.md** - Ce fichier (tu y es!)
2. **LOCAL-SETUP.md** - Guide détaillé
3. **WARP.md** - Documentation complète
4. **docs/SECURITY-CONTROLS.md** - Contrôles de sécurité

---

## 🎓 Next Steps

Après avoir testé en local:

1. ✅ Explorer Grafana dashboards
2. ✅ Tester MLflow model registry
3. ✅ Voir les traces dans Jaeger
4. ✅ Query Elasticsearch
5. ✅ Envoyer des données MQTT
6. ⏭️ Tester sur minikube (Kubernetes local)
7. ⏭️ Déployer en prod avec les 5 phases

---

## ✨ Fonctionnalités Disponibles

✅ **SIEM complet** (Elasticsearch + Kibana)  
✅ **Distributed Tracing** (Jaeger)  
✅ **Métriques** (Prometheus + Grafana)  
✅ **Model Registry** (MLflow)  
✅ **Data Pipeline** (Kafka)  
✅ **IoT Gateway** (MQTT)  
✅ **Observabilité corrélée** (OpenTelemetry)

---

## 💡 Pro Tips

- **Logs en temps réel**: `docker-compose logs -f`
- **Mémoire**: Docker Desktop → Settings → Resources → Memory (8GB min)
- **Performance**: Utilise WSL2 sur Windows
- **Backup**: Les volumes Docker persistent les données
- **Reset**: `docker-compose down -v` pour tout effacer

---

## 🆘 Aide

```bash
# Tout va mal? Reset complet:
docker-compose down -v
rm -rf monitoring/ edge-simulator/ observability/
./start-local.sh
```

---

**Status Docker**: ✅ v28.5.1 installé  
**Tu es PRÊT!** 🚀

```bash
./start-local.sh
```

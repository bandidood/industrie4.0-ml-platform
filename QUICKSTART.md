# 🚀 Quick Start - 5 Minutes Setup

## Option 1: Démarrage Automatique (Recommandé)

```bash
# Dans le répertoire du projet
./start-local.sh
```

Le script va:
1. ✅ Vérifier les prérequis (Docker, Docker Compose)
2. ✅ Créer les fichiers de configuration
3. ✅ Démarrer tous les services
4. ✅ Afficher les URLs d'accès

**Temps**: ~3 minutes

## Option 2: Démarrage Manuel

```bash
# 1. Démarrer la stack
docker-compose up -d

# 2. Attendre ~2 minutes

# 3. Vérifier que tout est OK
docker-compose ps
```

## 🌐 Accès aux Services

Après démarrage, ouvrir dans ton navigateur:

| Service | URL | Identifiants |
|---------|-----|--------------|
| **Grafana** | http://localhost:3000 | admin / admin |
| **Kibana** | http://localhost:5601 | - |
| **Prometheus** | http://localhost:9090 | - |
| **Jaeger** | http://localhost:16686 | - |
| **MLflow** | http://localhost:5000 | - |

## ⚡ Test Rapide

```bash
# Tester Elasticsearch
curl http://localhost:9200/_cluster/health?pretty

# Tester MLflow
curl http://localhost:5000/health

# Voir les logs
docker-compose logs -f
```

## 🎯 Configuration Minimale

Si tu as seulement 4-6 GB RAM disponible:

```bash
# Lancer seulement les services essentiels
docker-compose up -d elasticsearch kibana prometheus grafana mlflow
```

## 🛑 Arrêter

```bash
# Arrêter tous les services (garde les données)
docker-compose down

# Arrêter ET supprimer les données
docker-compose down -v
```

## 📚 Plus d'Infos

- **Guide complet**: `LOCAL-SETUP.md`
- **Documentation**: `WARP.md`
- **Sécurité**: `docs/SECURITY-CONTROLS.md`

## 🐛 Problème?

```bash
# Voir les logs d'un service
docker-compose logs -f [service_name]

# Redémarrer un service
docker-compose restart [service_name]

# Tout nettoyer et recommencer
docker-compose down -v
./start-local.sh
```

## ⚙️ Prérequis

- ✅ Docker Desktop >= 24.0 (tu as la v28.5.1)
- ✅ 8 GB RAM disponible pour Docker
- ✅ 20 GB d'espace disque

**Tu es prêt!** Lance `./start-local.sh` 🚀

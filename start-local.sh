#!/bin/bash
set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}╔════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║   Industry 4.0 ML Platform - Local Setup                 ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Check Docker
echo -e "${YELLOW}Checking prerequisites...${NC}"
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker not found. Please install Docker Desktop.${NC}"
    echo "Download from: https://www.docker.com/products/docker-desktop"
    exit 1
fi

if ! docker info &> /dev/null; then
    echo -e "${RED}❌ Docker daemon not running. Please start Docker Desktop.${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Docker is installed and running${NC}"

# Check Docker Compose
if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}❌ Docker Compose not found${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Docker Compose is installed${NC}"

# Create config directories
echo -e "\n${YELLOW}Creating configuration directories...${NC}"
mkdir -p monitoring edge-simulator observability

# Create Prometheus config
echo -e "${YELLOW}Creating Prometheus configuration...${NC}"
cat > monitoring/prometheus.yml <<'EOF'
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

# Create Grafana datasources
echo -e "${YELLOW}Creating Grafana datasources configuration...${NC}"
cat > monitoring/grafana-datasources.yml <<'EOF'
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

# Create MQTT config
echo -e "${YELLOW}Creating MQTT configuration...${NC}"
cat > edge-simulator/mosquitto.conf <<'EOF'
listener 1883
allow_anonymous true
EOF

# Create OpenTelemetry Collector config
echo -e "${YELLOW}Creating OpenTelemetry Collector configuration...${NC}"
cat > observability/otel-collector-config.yml <<'EOF'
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

echo -e "${GREEN}✓ Configuration files created${NC}"

# Start Docker Compose
echo -e "\n${YELLOW}Starting Docker Compose stack...${NC}"
echo -e "${YELLOW}This may take a few minutes on first run...${NC}"

docker-compose up -d

# Wait for services to be ready
echo -e "\n${YELLOW}Waiting for services to be ready...${NC}"
sleep 10

# Check services
echo -e "\n${YELLOW}Checking service status...${NC}"
docker-compose ps

# Test services
echo -e "\n${YELLOW}Testing services...${NC}"

# Test Elasticsearch
if curl -s http://localhost:9200/_cluster/health &> /dev/null; then
    echo -e "${GREEN}✓ Elasticsearch is ready${NC}"
else
    echo -e "${YELLOW}⏳ Elasticsearch is starting (may take 30-60s)${NC}"
fi

# Test Prometheus
if curl -s http://localhost:9090/-/ready &> /dev/null; then
    echo -e "${GREEN}✓ Prometheus is ready${NC}"
else
    echo -e "${YELLOW}⏳ Prometheus is starting${NC}"
fi

# Test MLflow
if curl -s http://localhost:5000/health &> /dev/null; then
    echo -e "${GREEN}✓ MLflow is ready${NC}"
else
    echo -e "${YELLOW}⏳ MLflow is starting${NC}"
fi

echo -e "\n${GREEN}╔════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║            🚀 Stack is starting!                           ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${YELLOW}Services will be available at:${NC}"
echo ""
echo -e "  📊 Grafana (Dashboards):     ${GREEN}http://localhost:3000${NC}"
echo -e "     Login: admin / admin"
echo ""
echo -e "  🔍 Kibana (SIEM):           ${GREEN}http://localhost:5601${NC}"
echo ""
echo -e "  📈 Prometheus (Metrics):    ${GREEN}http://localhost:9090${NC}"
echo ""
echo -e "  🔗 Jaeger (Tracing):        ${GREEN}http://localhost:16686${NC}"
echo ""
echo -e "  🤖 MLflow (Model Registry):  ${GREEN}http://localhost:5000${NC}"
echo ""
echo -e "  🔎 Elasticsearch (API):     ${GREEN}http://localhost:9200${NC}"
echo ""
echo -e "\n${YELLOW}Useful commands:${NC}"
echo ""
echo -e "  View logs:         ${GREEN}docker-compose logs -f${NC}"
echo -e "  Stop all:          ${GREEN}docker-compose down${NC}"
echo -e "  Restart service:   ${GREEN}docker-compose restart [service]${NC}"
echo -e "  Check status:      ${GREEN}docker-compose ps${NC}"
echo ""
echo -e "${YELLOW}📖 Documentation:${NC}"
echo -e "  - Local setup guide: LOCAL-SETUP.md"
echo -e "  - Full documentation: WARP.md"
echo -e "  - Security controls: docs/SECURITY-CONTROLS.md"
echo ""
echo -e "${GREEN}✨ Happy hacking!${NC}"

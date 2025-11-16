#!/bin/bash
set -e

echo "=================================================="
echo "Phase 0: Edge IoT/Gateway Mapping and Setup"
echo "=================================================="

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

check_command() {
    if command -v $1 &> /dev/null; then
        echo -e "${GREEN}✓${NC} $1 is installed"
    else
        echo -e "${RED}✗${NC} $1 is not installed. Please install it first."
        exit 1
    fi
}

echo -e "\n${YELLOW}Checking prerequisites...${NC}"
check_command kubectl
check_command k3s
check_command helm

echo -e "\n${YELLOW}Step 1: Creating edge-ingestion namespace${NC}"
kubectl create namespace edge-ingestion --dry-run=client -o yaml | kubectl apply -f -
kubectl label namespace edge-ingestion zone=edge --overwrite

echo -e "\n${YELLOW}Step 2: Deploying MQTT Gateway${NC}"
kubectl apply -f ../clusters/edge/configs/mqtt-gateway.yaml

echo -e "\n${YELLOW}Step 3: Deploying OPC-UA Gateway${NC}"
kubectl apply -f ../clusters/edge/configs/opcua-gateway.yaml

echo -e "\n${YELLOW}Step 4: Applying Network Policies${NC}"
kubectl apply -f ../clusters/edge/manifests/network-policy.yaml

echo -e "\n${YELLOW}Step 5: Generating TLS certificates for gateways${NC}"
# Generate self-signed certs for dev/test (use proper CA in production)
openssl req -x509 -newkey rsa:4096 -keyout mqtt-key.pem -out mqtt-cert.pem -days 365 -nodes \
    -subj "/CN=mqtt-gateway.edge-ingestion"
    
kubectl create secret tls mqtt-tls-certs \
    --cert=mqtt-cert.pem \
    --key=mqtt-key.pem \
    -n edge-ingestion --dry-run=client -o yaml | kubectl apply -f -

openssl req -x509 -newkey rsa:4096 -keyout opcua-key.pem -out opcua-cert.pem -days 365 -nodes \
    -subj "/CN=opcua-gateway.edge-ingestion"
    
kubectl create secret tls opcua-tls-certs \
    --cert=opcua-cert.pem \
    --key=opcua-key.pem \
    -n edge-ingestion --dry-run=client -o yaml | kubectl apply -f -

rm -f mqtt-key.pem mqtt-cert.pem opcua-key.pem opcua-cert.pem

echo -e "\n${YELLOW}Step 6: Waiting for gateway pods to be ready${NC}"
kubectl wait --for=condition=ready pod -l app=mqtt-gateway -n edge-ingestion --timeout=300s
kubectl wait --for=condition=ready pod -l app=opcua-gateway -n edge-ingestion --timeout=300s

echo -e "\n${YELLOW}Step 7: Validation checks${NC}"
MQTT_PODS=$(kubectl get pods -n edge-ingestion -l app=mqtt-gateway --no-headers | wc -l)
OPCUA_PODS=$(kubectl get pods -n edge-ingestion -l app=opcua-gateway --no-headers | wc -l)

if [ "$MQTT_PODS" -ge 1 ] && [ "$OPCUA_PODS" -ge 1 ]; then
    echo -e "${GREEN}✓ Edge gateways deployed successfully${NC}"
    echo "  - MQTT Gateway: $MQTT_PODS pods"
    echo "  - OPC-UA Gateway: $OPCUA_PODS pods"
else
    echo -e "${RED}✗ Deployment failed${NC}"
    exit 1
fi

echo -e "\n${GREEN}Phase 0 completed successfully!${NC}"
echo "Next step: Run ./phase-1-cluster-isolation.sh"

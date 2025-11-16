#!/bin/bash
set -e

echo "=================================================="
echo "Phase 3: Production Deployment"
echo "=================================================="

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "\n${YELLOW}Step 1: Deploying data pipeline (Kafka)${NC}"
kubectl create namespace data-pipeline --dry-run=client -o yaml | kubectl apply -f -
kubectl label namespace data-pipeline name=data-pipeline --overwrite
kubectl apply -f ../pipelines/etl/kafka-pipeline.yaml

echo -e "\n${YELLOW}Step 2: Deploying production inference cluster${NC}"
kubectl apply -f ../clusters/production/manifests/inference-deployment.yaml

echo -e "\n${YELLOW}Step 3: Configuring GPU nodes${NC}"
# Taint GPU nodes (run on each GPU node)
echo "Apply these commands on each GPU node:"
echo "  kubectl taint nodes <node-name> nvidia.com/gpu=true:NoSchedule"
echo "  kubectl taint nodes <node-name> production=true:NoSchedule"
echo "  kubectl label nodes <node-name> workload=ml-inference gpu=true zone=production"

echo -e "\n${YELLOW}Step 4: Applying DDoS protection${NC}"
kubectl apply -f ../infrastructure/network-policies/ddos-protection.yaml

echo -e "\n${YELLOW}Step 5: Deploying monitoring stack${NC}"
kubectl create namespace monitoring --dry-run=client -o yaml | kubectl apply -f -
kubectl label namespace monitoring name=monitoring --overwrite
kubectl apply -f ../monitoring/drift-detection/drift-monitor.yaml

echo -e "\n${YELLOW}Step 6: Waiting for inference pods${NC}"
kubectl wait --for=condition=ready pod -l app=ml-inference -n ml-inference --timeout=600s

echo -e "\n${YELLOW}Step 7: Validation checks${NC}"
INFERENCE_PODS=$(kubectl get pods -n ml-inference -l app=ml-inference --no-headers | wc -l)
echo "Inference pods running: $INFERENCE_PODS"

if [ "$INFERENCE_PODS" -ge 3 ]; then
    echo -e "${GREEN}✓${NC} Production inference cluster ready"
else
    echo -e "${RED}✗${NC} Not enough inference pods running"
    exit 1
fi

# Check HPA
HPA=$(kubectl get hpa -n ml-inference --no-headers | wc -l)
if [ "$HPA" -ge 1 ]; then
    echo -e "${GREEN}✓${NC} HPA configured"
else
    echo -e "${RED}✗${NC} HPA not found"
fi

echo -e "\n${GREEN}Phase 3 completed successfully!${NC}"
echo "Next step: Run ./phase-4-incident-response.sh"

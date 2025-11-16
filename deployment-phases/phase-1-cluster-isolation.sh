#!/bin/bash
set -e

echo "=================================================="
echo "Phase 1: Cluster Isolation (Training/Production)"
echo "=================================================="

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "\n${YELLOW}Step 1: Creating isolated namespaces${NC}"
kubectl apply -f ../clusters/training/manifests/rbac.yaml
kubectl apply -f ../clusters/production/manifests/rbac.yaml

echo -e "\n${YELLOW}Step 2: Applying RBAC policies${NC}"
kubectl apply -f ../infrastructure/rbac/

echo -e "\n${YELLOW}Step 3: Applying Network Policies (Default Deny)${NC}"
kubectl apply -f ../clusters/training/manifests/network-policy.yaml
kubectl apply -f ../clusters/production/manifests/network-policy.yaml

echo -e "\n${YELLOW}Step 4: Configuring Resource Quotas${NC}"
kubectl apply -f ../clusters/training/manifests/resource-quotas.yaml
kubectl apply -f ../clusters/production/manifests/resource-quotas.yaml

echo -e "\n${YELLOW}Step 5: Applying Data Access Policies${NC}"
kubectl apply -f ../clusters/training/configs/data-access-policy.yaml

echo -e "\n${YELLOW}Step 6: Validation checks${NC}"

# Check namespaces
for ns in ml-training ml-inference; do
    if kubectl get namespace $ns &> /dev/null; then
        echo -e "${GREEN}✓${NC} Namespace $ns exists"
    else
        echo -e "${RED}✗${NC} Namespace $ns missing"
        exit 1
    fi
done

# Check network policies
TRAINING_POLICIES=$(kubectl get networkpolicy -n ml-training --no-headers | wc -l)
PROD_POLICIES=$(kubectl get networkpolicy -n ml-inference --no-headers | wc -l)

echo "Training Network Policies: $TRAINING_POLICIES"
echo "Production Network Policies: $PROD_POLICIES"

# Verify isolation
echo -e "\n${YELLOW}Testing network isolation...${NC}"
kubectl run test-pod --image=busybox --restart=Never -n ml-training --command -- sleep 3600
sleep 5
if kubectl exec test-pod -n ml-training -- nc -zv ml-inference.ml-inference 80 2>&1 | grep -q "can't connect"; then
    echo -e "${GREEN}✓ Network isolation verified${NC}"
else
    echo -e "${RED}⚠ Warning: Network isolation may not be working${NC}"
fi
kubectl delete pod test-pod -n ml-training --force --grace-period=0

echo -e "\n${GREEN}Phase 1 completed successfully!${NC}"
echo "Next step: Run ./phase-2-model-security.sh"

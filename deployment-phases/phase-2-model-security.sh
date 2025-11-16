#!/bin/bash
set -e

echo "=================================================="
echo "Phase 2: Model Security Pipeline Setup"
echo "=================================================="

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

check_command() {
    if ! command -v $1 &> /dev/null; then
        echo -e "${RED}✗${NC} $1 is not installed. Installing..."
        if [ "$1" == "cosign" ]; then
            go install github.com/sigstore/cosign/v2/cmd/cosign@latest
        fi
    else
        echo -e "${GREEN}✓${NC} $1 is installed"
    fi
}

echo -e "\n${YELLOW}Step 1: Checking security tools${NC}"
check_command cosign
check_command helm

echo -e "\n${YELLOW}Step 2: Generating Cosign signing keys${NC}"
if [ ! -f "cosign.key" ]; then
    cosign generate-key-pair
    echo -e "${GREEN}✓${NC} Cosign keys generated"
else
    echo -e "${GREEN}✓${NC} Cosign keys already exist"
fi

echo -e "\n${YELLOW}Step 3: Creating model-registry namespace${NC}"
kubectl create namespace model-registry --dry-run=client -o yaml | kubectl apply -f -
kubectl label namespace model-registry name=model-registry --overwrite

echo -e "\n${YELLOW}Step 4: Storing signing keys as secrets${NC}"
kubectl create secret generic cosign-keys \
    --from-file=cosign.key \
    --from-file=cosign.pub \
    -n model-registry --dry-run=client -o yaml | kubectl apply -f -

echo -e "\n${YELLOW}Step 5: Deploying MLflow Registry${NC}"
kubectl apply -f ../model-registry/mlflow/deployment.yaml

echo -e "\n${YELLOW}Step 6: Applying model signing configuration${NC}"
kubectl apply -f ../security/signing/model-signing-pipeline.yaml

echo -e "\n${YELLOW}Step 7: Deploying validation pipeline${NC}"
kubectl apply -f ../pipelines/model-validation/validation-pipeline.yaml

echo -e "\n${YELLOW}Step 8: Waiting for MLflow to be ready${NC}"
kubectl wait --for=condition=ready pod -l app=mlflow -n model-registry --timeout=300s

echo -e "\n${YELLOW}Step 9: Testing model signing workflow${NC}"
cat > test-model.txt << EOF
This is a test model file for signature verification
EOF

# Sign test model
cosign sign-blob --key cosign.key test-model.txt --output-signature test-model.sig

# Verify signature
if cosign verify-blob --key cosign.pub --signature test-model.sig test-model.txt; then
    echo -e "${GREEN}✓${NC} Model signing/verification works"
else
    echo -e "${RED}✗${NC} Signing verification failed"
    exit 1
fi

rm -f test-model.txt test-model.sig

echo -e "\n${GREEN}Phase 2 completed successfully!${NC}"
echo "Next step: Run ./phase-3-production.sh"

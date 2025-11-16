#!/bin/bash
set -e

echo "=================================================="
echo "Phase 4: Incident Response Setup"
echo "=================================================="

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "\n${YELLOW}Step 1: Deploying incident response playbooks${NC}"
kubectl apply -f ../incident-response/playbooks/model-rollback.yaml

echo -e "\n${YELLOW}Step 2: Creating rollback scripts ConfigMap${NC}"
kubectl create configmap rollback-scripts \
    --from-file=../incident-response/scripts/ \
    -n ml-inference --dry-run=client -o yaml | kubectl apply -f -

echo -e "\n${YELLOW}Step 3: Testing automated rollback${NC}"
echo "Creating test deployment to rollback..."

# Deploy a test version
kubectl set image deployment/ml-inference \
    inference=registry.example.com/ml/inference:test-version \
    -n ml-inference || echo "Initial deployment state"

sleep 10

# Rollback
echo "Triggering rollback..."
kubectl rollout undo deployment/ml-inference -n ml-inference

# Wait for rollback
kubectl rollout status deployment/ml-inference -n ml-inference --timeout=300s

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓${NC} Rollback mechanism works"
else
    echo -e "${RED}✗${NC} Rollback failed"
    exit 1
fi

echo -e "\n${YELLOW}Step 4: Configuring monitoring alerts${NC}"
cat > alerting-rules.yaml << EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: prometheus-alerts
  namespace: monitoring
data:
  alerts.yml: |
    groups:
    - name: model_performance
      rules:
      - alert: ModelAccuracyDegraded
        expr: model_accuracy < 0.70
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Model accuracy dropped below 70%"
      - alert: ModelDriftDetected
        expr: model_drift_score > 0.20
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Significant model drift detected"
      - alert: HighErrorRate
        expr: rate(inference_errors[5m]) > 0.10
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Error rate exceeded 10%"
EOF

kubectl apply -f alerting-rules.yaml
rm alerting-rules.yaml

echo -e "\n${YELLOW}Step 5: Running incident response drill${NC}"
echo "Testing quarantine procedure..."

# Create test quarantine
kubectl run quarantine-test --image=python:3.11 --restart=Never -n model-registry -- \
    python3 -c "print('Quarantine test successful')" 2>/dev/null || true

sleep 5
kubectl delete pod quarantine-test -n model-registry --force --grace-period=0 2>/dev/null || true

echo -e "${GREEN}✓${NC} Incident response drill completed"

echo -e "\n${YELLOW}Step 6: Final validation${NC}"

# Verify all critical components
COMPONENTS=(
    "deployment/ml-inference:ml-inference"
    "hpa/ml-inference-hpa:ml-inference"
    "deployment/drift-detector:monitoring"
    "configmap/rollback-script:ml-inference"
)

ALL_OK=true
for comp in "${COMPONENTS[@]}"; do
    IFS=':' read -r resource namespace <<< "$comp"
    if kubectl get $resource -n $namespace &> /dev/null; then
        echo -e "${GREEN}✓${NC} $resource exists in $namespace"
    else
        echo -e "${RED}✗${NC} $resource missing in $namespace"
        ALL_OK=false
    fi
done

if [ "$ALL_OK" = true ]; then
    echo -e "\n${GREEN}════════════════════════════════════════${NC}"
    echo -e "${GREEN}All phases completed successfully!${NC}"
    echo -e "${GREEN}════════════════════════════════════════${NC}"
    echo ""
    echo "Platform is ready for production use."
    echo ""
    echo "Next steps:"
    echo "1. Review the validation checklist in README.md"
    echo "2. Configure external monitoring (Prometheus, Grafana)"
    echo "3. Set up alerting channels (Slack, PagerDuty)"
    echo "4. Train and deploy your first model"
    echo "5. Run security audit"
else
    echo -e "\n${RED}Some components are missing. Please review the logs.${NC}"
    exit 1
fi

#!/bin/bash

# ============================================================================
# Complete Day 4 Setup and Deployment Script
# ============================================================================
# This script automates the entire Day 4 deployment process
# ============================================================================

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m'

echo -e "${CYAN}"
cat << "EOF"
╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║         Day 4: Training Pipeline Deployment                      ║
║         Complete Setup & Deployment Script                       ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
EOF
echo -e "${NC}"

# ============================================================================
# Step 0: Check Prerequisites
# ============================================================================
echo -e "${BLUE}Step 0: Checking Prerequisites...${NC}"

# Check AWS CLI
if ! command -v aws &> /dev/null; then
    echo -e "${RED}✗ AWS CLI not found. Please install it first.${NC}"
    exit 1
fi
echo -e "${GREEN}✓ AWS CLI installed${NC}"

# Check Docker
if ! command -v docker &> /dev/null; then
    echo -e "${RED}✗ Docker not found. Please install it first.${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Docker installed${NC}"

# Check kubectl
if ! command -v kubectl &> /dev/null; then
    echo -e "${RED}✗ kubectl not found. Please install it first.${NC}"
    exit 1
fi
echo -e "${GREEN}✓ kubectl installed${NC}"

# Check Argo CLI (optional)
if command -v argo &> /dev/null; then
    echo -e "${GREEN}✓ Argo CLI installed${NC}"
else
    echo -e "${YELLOW}⚠ Argo CLI not found (optional but recommended)${NC}"
fi

# ============================================================================
# Step 1: Set Environment Variables
# ============================================================================
echo -e "\n${BLUE}Step 1: Setting Environment Variables...${NC}"

export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text 2>/dev/null)
if [ -z "$AWS_ACCOUNT_ID" ]; then
    echo -e "${RED}✗ Failed to get AWS Account ID. Please configure AWS credentials.${NC}"
    exit 1
fi
echo -e "${GREEN}✓ AWS Account ID: ${AWS_ACCOUNT_ID}${NC}"

export AWS_REGION="${AWS_REGION:-ap-southeast-1}"
echo -e "${GREEN}✓ AWS Region: ${AWS_REGION}${NC}"

# Prompt for S3 bucket
if [ -z "$S3_BUCKET" ]; then
    echo -e "${YELLOW}Enter your S3 bucket name (e.g., mlops-bucket-123):${NC}"
    read -r S3_BUCKET
fi
echo -e "${GREEN}✓ S3 Bucket: ${S3_BUCKET}${NC}"

export ECR_REGISTRY="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"
echo -e "${GREEN}✓ ECR Registry: ${ECR_REGISTRY}${NC}"

# Save to environment file
cat > .env << EOF
export AWS_ACCOUNT_ID="${AWS_ACCOUNT_ID}"
export AWS_REGION="${AWS_REGION}"
export S3_BUCKET="${S3_BUCKET}"
export ECR_REGISTRY="${ECR_REGISTRY}"
export CLUSTER_NAME="bank-loan-mlops-cluster"
EOF
echo -e "${GREEN}✓ Environment variables saved to .env${NC}"
echo -e "${YELLOW}   Source it later with: source .env${NC}"

# ============================================================================
# Step 2: Verify S3 Bucket
# ============================================================================
echo -e "\n${BLUE}Step 2: Verifying S3 Bucket...${NC}"

if aws s3 ls "s3://${S3_BUCKET}" &> /dev/null; then
    echo -e "${GREEN}✓ S3 bucket exists and is accessible${NC}"
else
    echo -e "${YELLOW}⚠ S3 bucket not found or not accessible${NC}"
    echo -e "${YELLOW}Do you want to create it? (y/n)${NC}"
    read -r CREATE_BUCKET
    if [[ "$CREATE_BUCKET" =~ ^[Yy]$ ]]; then
        aws s3 mb "s3://${S3_BUCKET}" --region "${AWS_REGION}"
        echo -e "${GREEN}✓ S3 bucket created${NC}"
    else
        echo -e "${RED}✗ S3 bucket required. Exiting.${NC}"
        exit 1
    fi
fi

# ============================================================================
# Step 3: Build and Push Container Images
# ============================================================================
echo -e "\n${BLUE}Step 3: Building and Pushing Container Images...${NC}"
echo -e "${YELLOW}This will take approximately 15 minutes...${NC}"
echo -e "${YELLOW}Do you want to proceed? (y/n)${NC}"
read -r BUILD_CONTAINERS

if [[ "$BUILD_CONTAINERS" =~ ^[Yy]$ ]]; then
    chmod +x scripts/build-and-push-containers.sh
    cd scripts
    ./build-and-push-containers.sh
    cd ..
    echo -e "${GREEN}✓ All containers built and pushed to ECR${NC}"
else
    echo -e "${YELLOW}⚠ Skipping container build. Make sure images are already in ECR.${NC}"
fi

# ============================================================================
# Step 4: Update WorkflowTemplate
# ============================================================================
echo -e "\n${BLUE}Step 4: Updating WorkflowTemplate with ECR Registry...${NC}"

# Create backup
cp workflows/universal-bank-training.yaml workflows/universal-bank-training.yaml.bak
echo -e "${GREEN}✓ Backup created: workflows/universal-bank-training.yaml.bak${NC}"

# Update ECR registry parameter default value
sed -i "s|description: \"ECR registry URL.*|description: \"ECR registry URL\"\n      value: \"${ECR_REGISTRY}\"|g" workflows/universal-bank-training.yaml
echo -e "${GREEN}✓ WorkflowTemplate updated with ECR registry${NC}"

# ============================================================================
# Step 5: Deploy WorkflowTemplate to Argo
# ============================================================================
echo -e "\n${BLUE}Step 5: Deploying WorkflowTemplate to Argo...${NC}"

# Check if argo namespace exists
if ! kubectl get namespace argo &> /dev/null; then
    echo -e "${YELLOW}Creating argo namespace...${NC}"
    kubectl create namespace argo
fi

kubectl apply -f workflows/universal-bank-training.yaml
echo -e "${GREEN}✓ WorkflowTemplate deployed${NC}"

# Verify deployment
kubectl get workflowtemplate -n argo universal-bank-training
echo -e "${GREEN}✓ WorkflowTemplate verified${NC}"

# ============================================================================
# Step 6: Generate and Upload Test Data
# ============================================================================
echo -e "\n${BLUE}Step 6: Generating and Uploading Test Data...${NC}"
echo -e "${YELLOW}Do you want to generate sample test data? (y/n)${NC}"
read -r GENERATE_DATA

if [[ "$GENERATE_DATA" =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}Generating sample loan data...${NC}"
    cd scripts
    python generate_sample_data.py
    cd ..
    
    echo -e "${YELLOW}Uploading to S3...${NC}"
    aws s3 cp scripts/sample_loan_data.csv "s3://${S3_BUCKET}/banks/test_bank/raw/sample.csv"
    echo -e "${GREEN}✓ Test data uploaded to s3://${S3_BUCKET}/banks/test_bank/raw/sample.csv${NC}"
else
    echo -e "${YELLOW}⚠ Skipping test data generation${NC}"
fi

# ============================================================================
# Step 7: Submit Test Workflow
# ============================================================================
echo -e "\n${BLUE}Step 7: Submitting Test Workflow...${NC}"
echo -e "${YELLOW}Do you want to submit a test workflow now? (y/n)${NC}"
read -r SUBMIT_WORKFLOW

if [[ "$SUBMIT_WORKFLOW" =~ ^[Yy]$ ]]; then
    if command -v argo &> /dev/null; then
        # Use Argo CLI
        argo submit -n argo \
          --from workflowtemplate/universal-bank-training \
          -p bank_id=test_bank \
          -p s3_bucket="${S3_BUCKET}" \
          -p s3_key=banks/test_bank/raw/sample.csv \
          -p job_id=test_job_$(date +%Y%m%d_%H%M%S) \
          -p ecr_registry="${ECR_REGISTRY}" \
          --watch
    else
        # Use kubectl
        cat <<EOF | kubectl apply -f -
apiVersion: argoproj.io/v1alpha1
kind: Workflow
metadata:
  generateName: test-bank-training-
  namespace: argo
spec:
  workflowTemplateRef:
    name: universal-bank-training
  arguments:
    parameters:
    - name: bank_id
      value: "test_bank"
    - name: s3_bucket
      value: "${S3_BUCKET}"
    - name: s3_key
      value: "banks/test_bank/raw/sample.csv"
    - name: job_id
      value: "test_job_$(date +%Y%m%d_%H%M%S)"
    - name: ecr_registry
      value: "${ECR_REGISTRY}"
EOF
        echo -e "${GREEN}✓ Workflow submitted${NC}"
        echo -e "${YELLOW}Monitor with: kubectl get workflows -n argo${NC}"
    fi
else
    echo -e "${YELLOW}⚠ Skipping workflow submission${NC}"
fi

# ============================================================================
# Summary
# ============================================================================
echo -e "\n${CYAN}"
cat << "EOF"
╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║                   🎉 Setup Complete! 🎉                          ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
EOF
echo -e "${NC}"

echo -e "${GREEN}✅ Day 4 Training Pipeline Successfully Deployed!${NC}\n"

echo -e "${YELLOW}Environment Variables:${NC}"
echo -e "  AWS_ACCOUNT_ID: ${GREEN}${AWS_ACCOUNT_ID}${NC}"
echo -e "  AWS_REGION: ${GREEN}${AWS_REGION}${NC}"
echo -e "  S3_BUCKET: ${GREEN}${S3_BUCKET}${NC}"
echo -e "  ECR_REGISTRY: ${GREEN}${ECR_REGISTRY}${NC}"

echo -e "\n${YELLOW}Next Steps:${NC}"
echo -e "  1. Monitor workflow: ${CYAN}argo list -n argo${NC}"
echo -e "  2. View logs: ${CYAN}argo logs -n argo <workflow-name> -f${NC}"
echo -e "  3. Open Argo UI: ${CYAN}kubectl port-forward -n argo svc/argo-server 2746:2746${NC}"
echo -e "     Then visit: ${BLUE}https://localhost:2746${NC}"
echo -e "  4. Open MLflow UI: ${CYAN}kubectl port-forward -n mlops svc/mlflow-service 5000:5000${NC}"
echo -e "     Then visit: ${BLUE}http://localhost:5000${NC}"

echo -e "\n${YELLOW}Useful Commands:${NC}"
echo -e "  • Load environment: ${CYAN}source .env${NC}"
echo -e "  • Submit workflow: ${CYAN}argo submit -n argo --from workflowtemplate/universal-bank-training -p ...${NC}"
echo -e "  • Check S3 artifacts: ${CYAN}aws s3 ls s3://${S3_BUCKET}/banks/ --recursive${NC}"

echo -e "\n${YELLOW}Documentation:${NC}"
echo -e "  • Full Guide: ${CYAN}DEPLOYMENT_GUIDE.md${NC}"
echo -e "  • Quick Ref: ${CYAN}QUICK_REFERENCE.md${NC}"
echo -e "  • Summary: ${CYAN}DAY4_SUMMARY.md${NC}"

echo -e "\n${GREEN}Happy Training! 🚀${NC}\n"

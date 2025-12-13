#!/bin/bash

set -e

echo "======================================"
echo "🚀 Bank Loan MLOps Infrastructure Setup"
echo "======================================"
echo ""

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check prerequisites
echo "📋 Checking prerequisites..."

check_command() {
    if ! command -v $1 &> /dev/null; then
        echo -e "${RED}❌ $1 is not installed${NC}"
        exit 1
    else
        echo -e "${GREEN}✅ $1 is installed${NC}"
    fi
}

check_command aws
check_command terraform
check_command kubectl

echo ""
echo "📍 Verifying AWS credentials..."
if aws sts get-caller-identity &> /dev/null; then
    echo -e "${GREEN}✅ AWS credentials configured${NC}"
    aws sts get-caller-identity
else
    echo -e "${RED}❌ AWS credentials not configured${NC}"
    echo "Run: aws configure"
    exit 1
fi

echo ""
echo "🏗️  Initializing Terraform..."
cd terraform
terraform init

echo ""
echo "📝 Validating Terraform configuration..."
terraform validate

echo ""
echo "📊 Planning infrastructure deployment..."
terraform plan -out=tfplan

echo ""
read -p "Do you want to apply this plan? (yes/no): " confirm

if [ "$confirm" == "yes" ]; then
    echo ""
    echo "🚀 Deploying infrastructure..."
    terraform apply tfplan
    
    echo ""
    echo "💾 Saving outputs..."
    terraform output -json > ../outputs.json
    
    echo ""
    echo "☸️  Configuring kubectl..."
    CLUSTER_NAME=$(terraform output -raw eks_cluster_name)
    AWS_REGION=$(terraform output -raw aws_region)
    aws eks update-kubeconfig --region $AWS_REGION --name $CLUSTER_NAME
    
    echo ""
    echo "✅ Verifying EKS cluster..."
    kubectl get nodes
    
    echo ""
    echo -e "${GREEN}======================================"
    echo "🎉 Infrastructure deployment complete!"
    echo "======================================${NC}"
    echo ""
    terraform output deployment_summary
    
else
    echo "❌ Deployment cancelled"
    rm -f tfplan
fi

cd ..
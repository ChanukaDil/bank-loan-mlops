#!/bin/bash

# ============================================================================
# Build and Push All Training Container Images to ECR
# ============================================================================

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}============================================================================${NC}"
echo -e "${BLUE}Building and Pushing Training Container Images${NC}"
echo -e "${BLUE}============================================================================${NC}"

# ============================================================================
# Configuration - UPDATE THESE VALUES
# ============================================================================
AWS_REGION="${AWS_REGION:-ap-southeast-1}"
AWS_ACCOUNT_ID="${AWS_ACCOUNT_ID}"

# Auto-detect AWS_ACCOUNT_ID if not set
if [ -z "$AWS_ACCOUNT_ID" ]; then
    echo -e "${YELLOW}AWS_ACCOUNT_ID not set, attempting to detect...${NC}"
    AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text 2>/dev/null)
    if [ -z "$AWS_ACCOUNT_ID" ]; then
        echo -e "${RED}ERROR: Failed to detect AWS_ACCOUNT_ID${NC}"
        echo "Please set it with: export AWS_ACCOUNT_ID=your_account_id"
        exit 1
    fi
    echo -e "${GREEN}✓ Detected AWS_ACCOUNT_ID: ${AWS_ACCOUNT_ID}${NC}"
fi

ECR_REGISTRY="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"

# Array of container directories and their ECR repository names
declare -A CONTAINERS=(
    ["data-validation"]="data-validation-worker"
    ["preprocessing"]="preprocessing-worker"
    ["training"]="training-worker"
    ["evaluation"]="evaluation-worker"
    ["registration"]="registration-worker"
)

# ============================================================================
# Login to ECR
# ============================================================================
echo -e "\n${YELLOW}Step 1: Logging into ECR...${NC}"
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $ECR_REGISTRY
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Successfully logged into ECR${NC}"
else
    echo -e "${RED}✗ Failed to login to ECR${NC}"
    exit 1
fi

# ============================================================================
# Build and Push Each Container
# ============================================================================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONTAINERS_DIR="$SCRIPT_DIR/../training-containers"

COUNTER=0
TOTAL_CONTAINERS=${#CONTAINERS[@]}

for CONTAINER_DIR in "${!CONTAINERS[@]}"; do
    COUNTER=$((COUNTER + 1))
    REPO_NAME="${CONTAINERS[$CONTAINER_DIR]}"
    IMAGE_TAG="latest"
    VERSION_TAG="v1"
    
    echo -e "\n${BLUE}============================================================================${NC}"
    echo -e "${BLUE}[${COUNTER}/${TOTAL_CONTAINERS}] Building: ${CONTAINER_DIR}${NC}"
    echo -e "${BLUE}============================================================================${NC}"
    
    # Check if directory exists
    if [ ! -d "$CONTAINERS_DIR/$CONTAINER_DIR" ]; then
        echo -e "${RED}✗ Directory not found: $CONTAINERS_DIR/$CONTAINER_DIR${NC}"
        continue
    fi
    
    # Check if Dockerfile exists
    if [ ! -f "$CONTAINERS_DIR/$CONTAINER_DIR/Dockerfile" ]; then
        echo -e "${RED}✗ Dockerfile not found in: $CONTAINERS_DIR/$CONTAINER_DIR${NC}"
        continue
    fi
    
    # Build the image
    echo -e "${YELLOW}Building image...${NC}"
    docker build -t ${CONTAINER_DIR}:${VERSION_TAG} "$CONTAINERS_DIR/$CONTAINER_DIR"
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Successfully built${NC}"
    else
        echo -e "${RED}✗ Failed to build: ${CONTAINER_DIR}${NC}"
        exit 1
    fi
    
    # Create ECR repository if it doesn't exist
    echo -e "${YELLOW}Ensuring ECR repository exists: ${REPO_NAME}${NC}"
    set +e  # Temporarily disable exit on error
    aws ecr describe-repositories --repository-names $REPO_NAME --region $AWS_REGION > /dev/null 2>&1
    REPO_EXISTS=$?
    set -e  # Re-enable exit on error
    if [ $REPO_EXISTS -ne 0 ]; then
        echo -e "${YELLOW}Creating ECR repository: ${REPO_NAME}${NC}"
        aws ecr create-repository \
            --repository-name $REPO_NAME \
            --region $AWS_REGION \
            --image-scanning-configuration scanOnPush=true \
            --encryption-configuration encryptionType=AES256
        echo -e "${GREEN}✓ Repository created${NC}"
    else
        echo -e "${GREEN}✓ Repository already exists${NC}"
    fi
    
    # Tag for ECR (both v1 and latest)
    docker tag ${CONTAINER_DIR}:${VERSION_TAG} ${ECR_REGISTRY}/${REPO_NAME}:${VERSION_TAG}
    docker tag ${CONTAINER_DIR}:${VERSION_TAG} ${ECR_REGISTRY}/${REPO_NAME}:${IMAGE_TAG}
    
    # Push both tags
    echo -e "${GREEN}Pushing ${REPO_NAME} to ECR...${NC}"
    docker push ${ECR_REGISTRY}/${REPO_NAME}:${VERSION_TAG}
    docker push ${ECR_REGISTRY}/${REPO_NAME}:${IMAGE_TAG}
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ ${CONTAINER_DIR} pushed successfully${NC}"
    else
        echo -e "${RED}✗ Failed to push: ${CONTAINER_DIR}${NC}"
        exit 1
    fi
    
    # Also tag with timestamp for versioning
    TIMESTAMP=$(date +%Y%m%d-%H%M%S)
    TIMESTAMP_TAG="${ECR_REGISTRY}/${REPO_NAME}:${TIMESTAMP}"
    docker tag ${CONTAINER_DIR}:${VERSION_TAG} $TIMESTAMP_TAG
    docker push $TIMESTAMP_TAG
    echo -e "${GREEN}✓ Also tagged: ${TIMESTAMP}${NC}"
done

# ============================================================================
# Summary
# ============================================================================
echo -e "\n${BLUE}============================================================================${NC}"
echo -e "${GREEN}✓ All containers built and pushed successfully!${NC}"
echo -e "${BLUE}============================================================================${NC}"

echo -e "\n${BLUE}Image URLs:${NC}"
for CONTAINER_DIR in "${!CONTAINERS[@]}"; do
    REPO_NAME="${CONTAINERS[$CONTAINER_DIR]}"
    echo -e "  ${ECR_REGISTRY}/${REPO_NAME}:v1"
    echo -e "  ${ECR_REGISTRY}/${REPO_NAME}:latest"
done

echo -e "\n${YELLOW}Next steps:${NC}"
echo -e "1. Update the WorkflowTemplate with your ECR registry:"
echo -e "   ${BLUE}ECR_REGISTRY=${ECR_REGISTRY}${NC}"
echo -e "2. Deploy the WorkflowTemplate:"
echo -e "   ${BLUE}kubectl apply -f workflows/universal-bank-training.yaml${NC}"
echo -e "3. Test the pipeline with sample data"

echo -e "\n${GREEN}Done!${NC}"

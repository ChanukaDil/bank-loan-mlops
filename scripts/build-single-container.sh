#!/bin/bash

# ============================================================================
# Build Single Training Container Image
# ============================================================================
# Usage: ./build-single-container.sh <container-name> [tag]
# Example: ./build-single-container.sh data-validation v1.0.0
# ============================================================================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Check arguments
if [ $# -lt 1 ]; then
    echo -e "${RED}Usage: $0 <container-name> [tag]${NC}"
    echo -e "Available containers:"
    echo -e "  - data-validation"
    echo -e "  - preprocessing"
    echo -e "  - training"
    echo -e "  - evaluation"
    echo -e "  - registration"
    exit 1
fi

CONTAINER_NAME=$1
IMAGE_TAG=${2:-latest}

# Map container names to ECR repository names
declare -A REPO_MAP=(
    ["data-validation"]="data-validation-worker"
    ["preprocessing"]="preprocessing-worker"
    ["training"]="training-worker"
    ["evaluation"]="evaluation-worker"
    ["registration"]="registration-worker"
)

if [ -z "${REPO_MAP[$CONTAINER_NAME]}" ]; then
    echo -e "${RED}Invalid container name: $CONTAINER_NAME${NC}"
    exit 1
fi

REPO_NAME="${REPO_MAP[$CONTAINER_NAME]}"

# Configuration
AWS_REGION="${AWS_REGION:-ap-southeast-1}"
AWS_ACCOUNT_ID="${AWS_ACCOUNT_ID}"

if [ -z "$AWS_ACCOUNT_ID" ]; then
    echo -e "${RED}ERROR: AWS_ACCOUNT_ID is not set${NC}"
    echo "Please set it with: export AWS_ACCOUNT_ID=your_account_id"
    exit 1
fi

ECR_REGISTRY="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"
FULL_IMAGE_NAME="${ECR_REGISTRY}/${REPO_NAME}:${IMAGE_TAG}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONTAINER_DIR="$SCRIPT_DIR/../training-containers/$CONTAINER_NAME"

echo -e "${BLUE}============================================================================${NC}"
echo -e "${BLUE}Building Container: ${CONTAINER_NAME}${NC}"
echo -e "${BLUE}============================================================================${NC}"

# Check if directory exists
if [ ! -d "$CONTAINER_DIR" ]; then
    echo -e "${RED}✗ Directory not found: $CONTAINER_DIR${NC}"
    exit 1
fi

# Build the image
echo -e "${YELLOW}Building image: ${FULL_IMAGE_NAME}${NC}"
docker build -t $FULL_IMAGE_NAME "$CONTAINER_DIR"

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Successfully built: ${FULL_IMAGE_NAME}${NC}"
else
    echo -e "${RED}✗ Failed to build: ${FULL_IMAGE_NAME}${NC}"
    exit 1
fi

# Ask if user wants to push
echo -e "\n${YELLOW}Do you want to push this image to ECR? (y/n)${NC}"
read -r PUSH_RESPONSE

if [[ "$PUSH_RESPONSE" =~ ^[Yy]$ ]]; then
    # Login to ECR
    echo -e "${YELLOW}Logging into ECR...${NC}"
    aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $ECR_REGISTRY
    
    # Create repository if needed
    echo -e "${YELLOW}Ensuring ECR repository exists...${NC}"
    aws ecr describe-repositories --repository-names $REPO_NAME --region $AWS_REGION > /dev/null 2>&1
    if [ $? -ne 0 ]; then
        echo -e "${YELLOW}Creating ECR repository: ${REPO_NAME}${NC}"
        aws ecr create-repository \
            --repository-name $REPO_NAME \
            --region $AWS_REGION \
            --image-scanning-configuration scanOnPush=true \
            --encryption-configuration encryptionType=AES256
    fi
    
    # Push the image
    echo -e "${YELLOW}Pushing image...${NC}"
    docker push $FULL_IMAGE_NAME
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Successfully pushed: ${FULL_IMAGE_NAME}${NC}"
    else
        echo -e "${RED}✗ Failed to push image${NC}"
        exit 1
    fi
fi

echo -e "\n${GREEN}Done!${NC}"

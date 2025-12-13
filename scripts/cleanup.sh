#!/bin/bash

set -e

echo "======================================"
echo "🗑️  Bank Loan MLOps Infrastructure Cleanup"
echo "======================================"
echo ""

# Color codes
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${YELLOW}⚠️  WARNING: This will destroy all infrastructure!${NC}"
echo ""
read -p "Are you sure you want to continue? Type 'destroy' to confirm: " confirm

if [ "$confirm" != "destroy" ]; then
    echo "❌ Cleanup cancelled"
    exit 0
fi

echo ""
echo "🗑️  Destroying infrastructure..."
cd terraform
terraform destroy -auto-approve

echo ""
echo "🧹 Cleaning up local files..."
rm -f tfplan
rm -f ../outputs.json

echo ""
echo "✅ Cleanup complete!"

cd ..
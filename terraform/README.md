# Bank Loan MLOps - Terraform Infrastructure

## Quick Start

### Prerequisites

- AWS CLI configured
- Terraform >= 1.6.0
- kubectl >= 1.28

### Initial Setup

1. **Set up remote backend:**

```bash
./scripts/setup-backend.sh
```

2. **Create terraform.tfvars:**

```bash
cp terraform.tfvars.example terraform.tfvars
# Edit with your values
```

3. **Generate strong password:**

```bash
openssl rand -base64 24
```

4. **Initialize and deploy:**

```bash
terraform init
terraform plan
terraform apply
```

### Architecture

```
VPC (10.0.0.0/16)
├── Public Subnets (2 AZs)
│   ├── NAT Gateway
│   └── Internet Gateway
└── Private Subnets (2 AZs)
    ├── EKS Cluster (1.28)
    │   └── Node Group (1-3 t3.micro SPOT)
    ├── RDS PostgreSQL (15.7)
    │   ├── application DB
    │   └── mlflow DB
    └── S3 Bucket
        ├── /banks
        ├── /mlflow-artifacts
        └── /argo-artifacts
```

### Cost Estimate

- **Monthly**: ~$110 USD
- **Daily**: ~$3.50 USD
- **Breakdown**:
  - EKS Control Plane: $73
  - EC2 (1x t3.micro SPOT): $3
  - NAT Gateway: $32
  - RDS (free tier): $0
  - S3 + ECR: $2-5

### Common Operations

**View resources:**

```bash
terraform state list
terraform show
```

**Update infrastructure:**

```bash
terraform plan
terraform apply
```

**Configure kubectl:**

```bash
aws eks update-kubeconfig \
  --name bank-loan-mlops-cluster \
  --region ap-southeast-1
```

**Destroy everything:**

```bash
./scripts/cleanup.sh
# or
terraform destroy
```

### Security

- ✅ Private subnets for EKS/RDS
- ✅ KMS encryption for RDS/S3
- ✅ Secrets Manager for passwords
- ✅ VPC Flow Logs enabled
- ✅ Security groups with least privilege

### Monitoring

- CloudWatch Dashboards
- Budget alerts at 80%, 90%, 100%
- Cost alarms (daily > $10)
- RDS CPU/Storage alarms
- EKS node health alarms

### Troubleshooting

**State locked:**

```bash
terraform force-unlock <LOCK_ID>
```

**Module errors:**

```bash
terraform init -upgrade
```

**Validation errors:**

```bash
terraform validate
```

### Support

- Main docs: `../README.md`
- Quick start: `../DAY1-QUICKSTART.md`
- Verification: `./scripts/verify.sh`

# 🏦 Bank Loan MLOps Infrastructure

Complete MLOps platform for automated bank loan credit risk modeling with multi-tenancy support.

## 🎯 Project Overview

This project implements a production-ready MLOps infrastructure for training and deploying credit risk models for multiple banks. Each bank can upload their loan data, and the system automatically trains, evaluates, and deploys custom models.

### Key Features

✅ **Multi-Bank Support** - Isolated training pipelines per bank  
✅ **Automated ML Pipeline** - From raw CSV to production model  
✅ **Quality Gates** - Automated validation and evaluation  
✅ **Experiment Tracking** - Full MLflow integration  
✅ **Model Registry** - Automated versioning and staging  
✅ **Scalable Architecture** - Kubernetes-native on AWS EKS  
✅ **Cost Optimized** - Designed for efficient resource usage

---

## 📚 Documentation

### 📖 Quick Start

- **[INDEX.md](INDEX.md)** - Complete documentation index
- **[QUICK_REFERENCE.md](QUICK_REFERENCE.md)** - Quick command reference
- **[DAY4_SUMMARY.md](DAY4_SUMMARY.md)** - Training pipeline overview

### 🚀 Deployment Guides

- **[DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)** - Step-by-step deployment
- **[terraform/README.md](terraform/README.md)** - Infrastructure setup
- **[training-containers/README.md](training-containers/README.md)** - Container details

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         AWS Cloud                               │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ EKS Cluster (Kubernetes)                                 │  │
│  │                                                          │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │  │
│  │  │   MLflow     │  │    Argo      │  │  Spring Boot │  │  │
│  │  │   Server     │  │  Workflows   │  │   Backend    │  │  │
│  │  └──────────────┘  └──────────────┘  └──────────────┘  │  │
│  │                                                          │  │
│  │  ┌──────────────────────────────────────────────────┐   │  │
│  │  │ Training Pipeline (5 Containers)                 │   │  │
│  │  │ Validation → Preprocessing → Training →          │   │  │
│  │  │ Evaluation → Registration                        │   │  │
│  │  └──────────────────────────────────────────────────┘   │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐      │
│  │    S3    │  │   ECR    │  │   RDS    │  │   VPC    │      │
│  │ Artifacts│  │ Containers│ │ Postgres │  │ Networking│     │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘      │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### Option 1: Automated Setup (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd bank-loan-mlops-infra

# Run automated setup
cd scripts
./setup-day4.sh
```

### Option 2: Manual Setup

```bash
# 1. Set environment variables
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export AWS_REGION="ap-southeast-1"
export S3_BUCKET="your-bucket-name"

# 2. Deploy infrastructure (if not already done)
cd terraform
terraform init
terraform apply

# 3. Build and push containers
cd ../scripts
./build-and-push-containers.sh

# 4. Deploy workflow
kubectl apply -f workflows/universal-bank-training.yaml

# 5. Test the pipeline
argo submit -n argo \
  --from workflowtemplate/universal-bank-training \
  -p bank_id=test_bank \
  -p s3_bucket=$S3_BUCKET \
  -p s3_key=banks/test_bank/raw/sample.csv \
  -p job_id=test_job_001 \
  -p ecr_registry=$ECR_REGISTRY
```

---

## 📦 Components

### Infrastructure (Terraform)

- **VPC** with public/private subnets
- **EKS Cluster** for container orchestration
- **RDS PostgreSQL** for metadata storage
- **S3 Buckets** for artifacts and data
- **ECR Repositories** for container images

### Training Pipeline (5 Containers)

| Container           | Purpose                  | Tech Stack                     |
| ------------------- | ------------------------ | ------------------------------ |
| **Data Validation** | Validate CSV quality     | Python, Pandas, Boto3          |
| **Preprocessing**   | Clean & transform data   | Scikit-learn, Imbalanced-learn |
| **Training**        | Train XGBoost model      | XGBoost, MLflow                |
| **Evaluation**      | Check quality thresholds | MLflow, Python                 |
| **Registration**    | Register to production   | MLflow, BentoML                |

### Supporting Services

- **MLflow** - Experiment tracking & model registry
- **Argo Workflows** - Pipeline orchestration
- **Spring Boot** - Backend API (planned integration)

---

## 🎯 ML Pipeline Flow

```
1. Bank uploads CSV to S3
        ↓
2. Validation checks data quality
        ↓
3. Preprocessing cleans & balances data
        ↓
4. Training builds XGBoost model
        ↓
5. Evaluation checks thresholds:
   - Recall ≥ 0.65
   - Precision ≥ 0.50
   - ROC-AUC ≥ 0.70
        ↓
6. Registration (if approved):
   - MLflow Model Registry
   - BentoML for serving
   - Webhook to backend
```

---

## 📊 Quality Thresholds

Models must meet these thresholds for production deployment:

| Metric        | Threshold | Business Justification                   |
| ------------- | --------- | ---------------------------------------- |
| **Recall**    | ≥ 0.65    | Catch at least 65% of loan defaults      |
| **Precision** | ≥ 0.50    | 50% of flagged loans are actual defaults |
| **ROC-AUC**   | ≥ 0.70    | Overall discriminative ability           |

---

## 🔧 Technology Stack

### Infrastructure

- **AWS EKS** - Kubernetes service
- **Terraform** - Infrastructure as Code
- **AWS S3** - Object storage
- **AWS RDS** - PostgreSQL database
- **AWS ECR** - Container registry

### ML & Data Processing

- **XGBoost** - Gradient boosting algorithm
- **Scikit-learn** - Data preprocessing
- **Imbalanced-learn** - SMOTE-Tomek resampling
- **Pandas** - Data manipulation
- **NumPy** - Numerical computing

### MLOps Tools

- **Argo Workflows** - Pipeline orchestration
- **MLflow** - Experiment tracking & model registry
- **BentoML** - Model serving framework
- **Docker** - Containerization

### Languages & Frameworks

- **Python 3.9** - ML pipeline code
- **Bash** - Automation scripts
- **YAML** - Configuration files

---

## 📁 Project Structure

```
bank-loan-mlops-infra/
├── terraform/                    # Infrastructure as Code
│   ├── main.tf                  # Main Terraform config
│   ├── modules/                 # Reusable modules
│   └── terraform.tfvars         # Configuration values
│
├── training-containers/          # ML Pipeline containers
│   ├── data-validation/         # Step 1: Validate data
│   ├── preprocessing/           # Step 2: Clean & transform
│   ├── training/                # Step 3: Train model
│   ├── evaluation/              # Step 4: Check thresholds
│   └── registration/            # Step 5: Register model
│
├── workflows/                    # Argo Workflows
│   └── universal-bank-training.yaml
│
├── scripts/                      # Automation scripts
│   ├── setup-day4.sh            # Complete setup
│   ├── build-and-push-containers.sh
│   └── generate_sample_data.py
│
├── kubernetes/                   # K8s manifests
│   └── mlflow/                  # MLflow deployment
│
├── INDEX.md                      # Documentation index
├── DEPLOYMENT_GUIDE.md          # Deployment instructions
├── QUICK_REFERENCE.md           # Command reference
├── DAY4_SUMMARY.md              # Implementation summary
└── README.md                     # This file
```

---

## 🧪 Testing

### Generate Test Data

```bash
python scripts/generate_sample_data.py
aws s3 cp sample_loan_data.csv s3://$S3_BUCKET/banks/test_bank/raw/
```

### Run Test Pipeline

```bash
argo submit -n argo \
  --from workflowtemplate/universal-bank-training \
  -p bank_id=test_bank \
  -p s3_bucket=$S3_BUCKET \
  -p s3_key=banks/test_bank/raw/sample_loan_data.csv \
  -p job_id=test_$(date +%s) \
  -p ecr_registry=$ECR_REGISTRY \
  --watch
```

### Monitor Execution

```bash
# List workflows
argo list -n argo

# Watch logs
argo logs -n argo <workflow-name> -f

# Check MLflow
kubectl port-forward -n mlops svc/mlflow-service 5000:5000
# Visit: http://localhost:5000
```

---

## 📈 Performance

### Expected Execution Times

- **Validation**: 30s - 1m
- **Preprocessing**: 2m - 5m
- **Training**: 5m - 10m
- **Evaluation**: 30s - 1m
- **Registration**: 1m - 2m
- **Total Pipeline**: 15-20 minutes

### Resource Usage

- **Total Memory**: ~8GB across all pods
- **Total CPU**: ~5 cores
- **Storage**: S3 (pay per use)
- **Cost Estimate**: ~$50-100/month (t3.small nodes)

---

## 🔒 Security

- ✅ VPC isolation with public/private subnets
- ✅ IAM roles for service accounts (IRSA)
- ✅ Secrets managed via Kubernetes secrets
- ✅ ECR image scanning enabled
- ✅ RDS encrypted at rest
- ✅ S3 encryption with AES256

---

## 📊 Monitoring & Observability

### Available Metrics

- Workflow execution status (Argo)
- Model performance metrics (MLflow)
- Resource utilization (Kubernetes)
- Pipeline success/failure rates

### Access Points

- **Argo UI**: `kubectl port-forward -n argo svc/argo-server 2746:2746`
- **MLflow UI**: `kubectl port-forward -n mlops svc/mlflow-service 5000:5000`
- **Kubernetes Dashboard**: (if deployed)

---

## 🚧 Roadmap

### Completed ✅

- [x] Infrastructure setup (Terraform)
- [x] MLflow deployment
- [x] Argo Workflows setup
- [x] 5-step training pipeline
- [x] Container images
- [x] Quality thresholds
- [x] Documentation

### In Progress 🔄

- [ ] Spring Boot API integration
- [ ] Real-time status updates
- [ ] Web dashboard

### Planned 📋

- [ ] Model serving with BentoML
- [ ] A/B testing framework
- [ ] Advanced monitoring (Prometheus/Grafana)
- [ ] CI/CD pipeline
- [ ] Multi-region support

---

## 🤝 Contributing

### Development Workflow

1. Create feature branch
2. Make changes
3. Test locally
4. Build and test containers
5. Submit pull request

### Code Standards

- Python: PEP 8
- Terraform: Official style guide
- Documentation: Markdown with clear structure

---

## 📞 Support

### Documentation

- **Getting Started**: [INDEX.md](INDEX.md)
- **Deployment**: [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)
- **Quick Reference**: [QUICK_REFERENCE.md](QUICK_REFERENCE.md)
- **Troubleshooting**: See DEPLOYMENT_GUIDE.md

### Common Issues

1. **Image Pull Error**: Check ECR access and image tags
2. **S3 Access Denied**: Verify IAM service account
3. **MLflow Connection**: Check service status and network
4. **Out of Memory**: Scale up nodes or adjust limits

---

## 📄 License

[Your License Here]

---

## 👥 Team

**MLOps Team**

- Infrastructure Management
- Pipeline Development
- Model Deployment
- System Monitoring

---

## 🎉 Acknowledgments

Built with:

- AWS for cloud infrastructure
- Argo community for workflow orchestration
- MLflow community for experiment tracking
- XGBoost team for the ML algorithm
- Open source community for various tools

---

**Status**: Production Ready ✅  
**Version**: 1.0.0  
**Last Updated**: December 12, 2025

**Ready to deploy?** Start with [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) or run `scripts/setup-day4.sh`

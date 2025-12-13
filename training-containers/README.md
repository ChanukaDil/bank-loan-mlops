# Training Containers

This directory contains 5 containerized microservices that form the MLOps training pipeline.

## 🏗️ Architecture

```
┌─────────────────┐
│ Data Validation │ → Validates CSV quality
└────────┬────────┘
         ↓
┌─────────────────┐
│  Preprocessing  │ → Cleans & transforms data
└────────┬────────┘
         ↓
┌─────────────────┐
│    Training     │ → Trains XGBoost model
└────────┬────────┘
         ↓
┌─────────────────┐
│   Evaluation    │ → Checks quality thresholds
└────────┬────────┘
         ↓
┌─────────────────┐
│  Registration   │ → Registers to MLflow/BentoML
└─────────────────┘
```

## 📦 Containers

### 1. Data Validation

**Directory:** `data-validation/`  
**Image:** `data-validation-worker`  
**Size:** ~400MB

Validates incoming CSV data for quality and completeness.

**Checks:**

- Minimum 100 rows
- Required columns exist (`loan_status`, `loan_amnt`, `int_rate`, `annual_inc`)
- No completely empty columns
- < 80% missing values per column
- Target variable has ≥ 2 classes

**Inputs:**

- `bank_id`: Bank identifier
- `s3_bucket`: S3 bucket name
- `s3_key`: Path to raw CSV file

**Outputs:**

- `validation_report.json` → S3
- `is_valid.txt` → Argo parameter

**Example:**

```bash
docker run \
  -e AWS_REGION=ap-southeast-1 \
  data-validation-worker:latest \
  test_bank \
  my-bucket \
  banks/test_bank/raw/data.csv
```

---

### 2. Preprocessing

**Directory:** `preprocessing/`  
**Image:** `preprocessing-worker`  
**Size:** ~800MB

Cleans and transforms raw data into ML-ready format.

**Operations:**

- Handle missing values (median for numeric, mode for categorical)
- Encode categorical variables (LabelEncoder)
- Scale features (RobustScaler)
- Train/test split (80/20, stratified)
- Apply SMOTE-Tomek to training set only

**Inputs:**

- `bank_id`: Bank identifier
- `s3_bucket`: S3 bucket name
- `s3_key`: Path to validated CSV

**Outputs:**

- `processed_data.npz` → S3 (X_train, X_test, y_train, y_test)
- `scaler.pkl` → S3
- `label_encoders.pkl` → S3
- `feature_names.json` → S3
- `data_path.txt` → Argo parameter

**Example:**

```bash
docker run \
  -e AWS_REGION=ap-southeast-1 \
  preprocessing-worker:latest \
  test_bank \
  my-bucket \
  banks/test_bank/raw/data.csv
```

---

### 3. Training

**Directory:** `training/`  
**Image:** `training-worker`  
**Size:** ~1.2GB

Trains XGBoost classifier and logs to MLflow.

**Model Parameters:**

- `max_depth`: 8
- `learning_rate`: 0.03
- `n_estimators`: 300
- `eval_metric`: 'aucpr'
- `objective`: 'binary:logistic'

**Inputs:**

- `bank_id`: Bank identifier
- `s3_bucket`: S3 bucket name
- `data_path`: Path to preprocessed data
- `mlflow_tracking_uri`: MLflow server URL

**Outputs:**

- `model.pkl` → S3
- `metrics.json` → S3
- MLflow experiment and run
- `mlflow_run_id.txt` → Argo parameter

**Logged Metrics:**

- Accuracy, Precision, Recall, F1-Score
- ROC-AUC, Average Precision
- Confusion Matrix (TN, FP, FN, TP)

**Example:**

```bash
docker run \
  -e AWS_REGION=ap-southeast-1 \
  -e MLFLOW_TRACKING_URI=http://mlflow:5000 \
  training-worker:latest \
  test_bank \
  my-bucket \
  banks/test_bank/preprocessed/20241212_120000 \
  http://mlflow:5000
```

---

### 4. Evaluation

**Directory:** `evaluation/`  
**Image:** `evaluation-worker`  
**Size:** ~600MB

Evaluates model against business quality thresholds.

**Thresholds:**

- **Recall ≥ 0.65**: Catch at least 65% of defaults
- **Precision ≥ 0.50**: 50% of flagged loans are actual defaults
- **ROC-AUC ≥ 0.70**: Overall discriminative ability

**Inputs:**

- `bank_id`: Bank identifier
- `s3_bucket`: S3 bucket name
- `mlflow_run_id`: MLflow run ID
- `mlflow_tracking_uri`: MLflow server URL

**Outputs:**

- `evaluation_report.json` → S3
- `approved.txt` → Argo parameter (true/false)

**Example:**

```bash
docker run \
  -e AWS_REGION=ap-southeast-1 \
  -e MLFLOW_TRACKING_URI=http://mlflow:5000 \
  evaluation-worker:latest \
  test_bank \
  my-bucket \
  abc123-run-id \
  http://mlflow:5000
```

---

### 5. Registration

**Directory:** `registration/`  
**Image:** `registration-worker`  
**Size:** ~900MB

Registers approved models to MLflow Model Registry and BentoML.

**Operations:**

- Register model in MLflow Model Registry
- Transition to "Production" stage
- Save to BentoML with metadata
- Send webhook to Spring Boot backend

**Inputs:**

- `bank_id`: Bank identifier
- `s3_bucket`: S3 bucket name
- `mlflow_run_id`: MLflow run ID
- `approved`: Approval status (true/false)
- `mlflow_tracking_uri`: MLflow server URL
- `spring_boot_url`: Backend API URL
- `job_id`: Job tracking ID

**Outputs:**

- Registered model in MLflow
- BentoML model
- `registration_report.json` → S3
- Webhook to Spring Boot

**Example:**

```bash
docker run \
  -e AWS_REGION=ap-southeast-1 \
  -e MLFLOW_TRACKING_URI=http://mlflow:5000 \
  registration-worker:latest \
  test_bank \
  my-bucket \
  abc123-run-id \
  true \
  http://mlflow:5000 \
  http://spring-boot:8080 \
  job_001
```

---

## 🛠️ Building Containers

### Build All

```bash
cd scripts
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
./build-and-push-containers.sh
```

### Build Single Container

```bash
cd scripts
./build-single-container.sh data-validation latest
```

### Manual Build

```bash
cd training-containers/data-validation
docker build -t data-validation-worker:latest .
```

---

## 🧪 Testing Locally

### Test Data Validation

```bash
# Create test data
python scripts/generate_sample_data.py

# Upload to S3
aws s3 cp sample_loan_data.csv s3://my-bucket/test/data.csv

# Run container
docker run \
  -e AWS_ACCESS_KEY_ID=$AWS_ACCESS_KEY_ID \
  -e AWS_SECRET_ACCESS_KEY=$AWS_SECRET_ACCESS_KEY \
  -e AWS_REGION=ap-southeast-1 \
  data-validation-worker:latest \
  test_bank \
  my-bucket \
  test/data.csv
```

### Test Preprocessing

```bash
docker run \
  -e AWS_ACCESS_KEY_ID=$AWS_ACCESS_KEY_ID \
  -e AWS_SECRET_ACCESS_KEY=$AWS_SECRET_ACCESS_KEY \
  -e AWS_REGION=ap-southeast-1 \
  preprocessing-worker:latest \
  test_bank \
  my-bucket \
  test/data.csv
```

### Test with Docker Compose

```yaml
version: "3.8"
services:
  validation:
    image: data-validation-worker:latest
    environment:
      - AWS_REGION=ap-southeast-1
    command: ["test_bank", "my-bucket", "test/data.csv"]
```

---

## 📊 Resource Requirements

| Container     | Memory (Request) | Memory (Limit) | CPU (Request) | CPU (Limit) |
| ------------- | ---------------- | -------------- | ------------- | ----------- |
| Validation    | 512Mi            | 1Gi            | 500m          | 1000m       |
| Preprocessing | 2Gi              | 4Gi            | 1000m         | 2000m       |
| Training      | 3Gi              | 6Gi            | 2000m         | 4000m       |
| Evaluation    | 512Mi            | 1Gi            | 500m          | 1000m       |
| Registration  | 1Gi              | 2Gi            | 500m          | 1000m       |

---

## 🔧 Troubleshooting

### Container fails to start

```bash
# Check container logs
docker logs <container-id>

# Run with interactive shell
docker run -it --entrypoint /bin/bash data-validation-worker:latest
```

### AWS credentials issues

```bash
# Test AWS access
docker run --rm \
  -e AWS_ACCESS_KEY_ID=$AWS_ACCESS_KEY_ID \
  -e AWS_SECRET_ACCESS_KEY=$AWS_SECRET_ACCESS_KEY \
  amazon/aws-cli s3 ls
```

### S3 access denied

```bash
# Check bucket access
aws s3 ls s3://my-bucket/

# Verify IAM permissions
aws iam get-user
```

### Python package issues

```bash
# Rebuild with --no-cache
docker build --no-cache -t data-validation-worker:latest .

# Check installed packages
docker run --rm data-validation-worker:latest pip list
```

---

## 📝 Development Guidelines

### Adding New Dependencies

1. Update `requirements.txt` in the container directory
2. Rebuild the container
3. Test locally before pushing to ECR

### Modifying Scripts

1. Edit the Python script in the container directory
2. Test locally with Docker
3. Rebuild and push to ECR
4. Update WorkflowTemplate if parameters changed

### Version Management

- Use semantic versioning: `v1.0.0`, `v1.1.0`, `v2.0.0`
- Tag images with version and `latest`
- Keep `latest` tag for development
- Use specific versions in production

---

## 🚀 Deployment

### Push to ECR

```bash
# Login to ECR
aws ecr get-login-password --region ap-southeast-1 | \
  docker login --username AWS --password-stdin \
  $AWS_ACCOUNT_ID.dkr.ecr.ap-southeast-1.amazonaws.com

# Tag image
docker tag data-validation-worker:latest \
  $AWS_ACCOUNT_ID.dkr.ecr.ap-southeast-1.amazonaws.com/data-validation-worker:latest

# Push image
docker push $AWS_ACCOUNT_ID.dkr.ecr.ap-southeast-1.amazonaws.com/data-validation-worker:latest
```

### Use in Argo

Update `workflows/universal-bank-training.yaml`:

```yaml
container:
  image: "{{workflow.parameters.ecr_registry}}/data-validation-worker:latest"
  imagePullPolicy: Always
```

---

## 📚 Additional Resources

- [Docker Best Practices](https://docs.docker.com/develop/dev-best-practices/)
- [AWS ECR Documentation](https://docs.aws.amazon.com/ecr/)
- [Argo Workflows Container Templates](https://argoproj.github.io/argo-workflows/workflow-templates/)

---

**Last Updated:** December 12, 2025  
**Maintained By:** MLOps Team

# MLflow Access Guide for Bank Loan MLOps Platform

## Overview

MLflow is deployed in the `mlops` namespace and provides experiment tracking, model registry, and artifact storage for the multi-tenant credit risk prediction platform.

## Access Information

### Internal Access (From within Kubernetes)

- **Service Name**: `mlflow-service`
- **Namespace**: `mlops`
- **Port**: `5000`
- **Full URL**: `http://mlflow-service.mlops.svc.cluster.local:5000`

### External Access (Development)

- **Method**: Port Forward
- **Command**: `kubectl port-forward -n mlops svc/mlflow-service 5000:5000`
- **URL**: `http://localhost:5000`

### Production Access (via Ingress)

If Ingress is configured:

- **URL**: [To be determined after ALB provisioning]

## Configuration

### Backend Store (PostgreSQL RDS)

- **Database**: `mlflow`
- **Host**: ``
- **Port**: `5432`
- **Connection**: Managed via Kubernetes Secret `mlflow-db-secret`

### Artifact Store (S3)

- **Bucket**: ``
- **Region**: ``
- **Path**: `s3:///mlflow-artifacts/`
- **Access**: Via IRSA (IAM Roles for Service Accounts)

## Experiments

### Per-Bank Experiments

1. **commercial_bank_ceylon_credit_risk**

   - Purpose: Credit risk models for Commercial Bank of Ceylon
   - Tags: `bank=commercial_bank_ceylon`, `model_type=credit_risk`

2. **sampath_bank_credit_risk**

   - Purpose: Credit risk models for Sampath Bank
   - Tags: `bank=sampath_bank`, `model_type=credit_risk`

3. **hnb_credit_risk**
   - Purpose: Credit risk models for Hatton National Bank
   - Tags: `bank=hnb`, `model_type=credit_risk`

## Python Client Usage

### Basic Setup

```python
import mlflow

# Set tracking URI
mlflow.set_tracking_uri("http://mlflow-service.mlops.svc.cluster.local:5000")

# Or for local development
mlflow.set_tracking_uri("http://localhost:5000")
```

### Creating Runs

```python
# Set experiment
mlflow.set_experiment("commercial_bank_ceylon_credit_risk")

# Start run
with mlflow.start_run(run_name="autoencoder_training") as run:
    # Log parameters
    mlflow.log_param("model_type", "autoencoder")
    mlflow.log_param("epochs", 50)

    # Log metrics
    mlflow.log_metric("accuracy", 0.9414)
    mlflow.log_metric("loss", 0.0234)

    # Log model
    mlflow.sklearn.log_model(model, "model")
```

## Spring Boot Integration

### application.yml Configuration

```yaml
mlflow:
  tracking-uri: http://mlflow-service.mlops.svc.cluster.local:5000
  experiment-name: ${bank.code}_credit_risk
  artifact-location: s3:///mlflow-artifacts
```

### Environment Variables

```bash
MLFLOW_TRACKING_URI=http://mlflow-service.mlops.svc.cluster.local:5000
MLFLOW_S3_ENDPOINT_URL=https://s3..amazonaws.com
AWS_DEFAULT_REGION=
```

## Argo Workflows Integration

### Template Example

```yaml
- name: model-training
  container:
    image: your-training-image
    env:
      - name: MLFLOW_TRACKING_URI
        value: "http://mlflow-service.mlops.svc.cluster.local:5000"
      - name: MLFLOW_EXPERIMENT_NAME
        value: "commercial_bank_ceylon_credit_risk"
```

## Monitoring

### Health Check

```bash
curl http://mlflow-service.mlops.svc.cluster.local:5000/health
```

### View Logs

```bash
kubectl logs -n mlops -l app=mlflow --tail=100 -f
```

### Check Resources

```bash
kubectl top pod -n mlops -l app=mlflow
```

## Troubleshooting

### Connection Issues

1. Verify pod is running: `kubectl get pods -n mlops -l app=mlflow`
2. Check logs: `kubectl logs -n mlops <pod-name>`
3. Verify service: `kubectl get svc -n mlops mlflow-service`

### S3 Access Issues

1. Verify service account: `kubectl get sa mlflow-server -n mlops -o yaml`
2. Check IAM role annotation
3. Verify S3 bucket permissions

### Database Connection Issues

1. Check secret: `kubectl get secret mlflow-db-secret -n mlops`
2. Verify RDS connectivity from pod:
   ```bash
   kubectl exec -it -n mlops <mlflow-pod> -- sh
   nc -zv  5432
   ```

## Best Practices

1. **Experiment Naming**: Use bank code + model type format
2. **Run Naming**: Include date and model version
3. **Tagging**: Always tag runs with bank, model_type, and environment
4. **Artifact Organization**: Use consistent folder structure in S3
5. **Model Registry**: Register production models with stage tags

## Security Notes

- MLflow UI has no authentication (intended for internal use only)
- Access controlled via Kubernetes network policies
- S3 access via IRSA (no access keys)
- Database credentials stored in Kubernetes secrets
- Consider enabling authentication for production

---

# Ensure these variables are set first:

The script uses environment variables that need to be defined:

${RDS_ENDPOINT} - Your PostgreSQL RDS endpoint
${S3_BUCKET} - Your S3 artifact bucket name
${AWS_REGION} - Your AWS region

export RDS_ENDPOINT="your-rds-endpoint"
export S3_BUCKET="your-s3-bucket-name"
export AWS_REGION="your-aws-region"

# Then run the script

bash <script-file>

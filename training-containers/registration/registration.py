import sys
import json
import logging
import pickle
import boto3
import requests
from datetime import datetime
import mlflow
import mlflow.sklearn
import bentoml

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ModelRegistrar:
    def __init__(self, bank_id: str, s3_bucket: str, mlflow_run_id: str, 
                 approved: str, mlflow_tracking_uri: str, spring_boot_url: str, job_id: str):
        self.bank_id = bank_id
        self.s3_bucket = s3_bucket
        self.mlflow_run_id = mlflow_run_id
        self.approved = approved.lower() == 'true'
        self.mlflow_tracking_uri = mlflow_tracking_uri
        self.spring_boot_url = spring_boot_url
        self.job_id = job_id
        self.s3_client = boto3.client('s3')
        self.model_name = f"credit_risk_{bank_id}"
    
    def setup_mlflow(self):
        """Setup MLflow connection"""
        logger.info(f"Setting up MLflow connection...")
        logger.info(f"MLflow Tracking URI: {self.mlflow_tracking_uri}")
        mlflow.set_tracking_uri(self.mlflow_tracking_uri)
        logger.info("✓ MLflow connected")
    
    def register_model_in_mlflow(self):
        """Register model in MLflow Model Registry"""
        logger.info("=" * 60)
        logger.info("REGISTERING MODEL IN MLFLOW")
        logger.info("=" * 60)
        
        try:
            # Get the run
            run = mlflow.get_run(self.mlflow_run_id)
            metrics = run.data.metrics
            
            # Get model URI
            model_uri = f"runs:/{self.mlflow_run_id}/model"
            
            # Register model
            logger.info(f"Registering model: {self.model_name}")
            model_version = mlflow.register_model(model_uri, self.model_name)
            
            logger.info(f"✓ Model registered: {self.model_name}")
            logger.info(f"✓ Version: {model_version.version}")
            
            # Transition to Production stage
            client = mlflow.tracking.MlflowClient()
            client.transition_model_version_stage(
                name=self.model_name,
                version=model_version.version,
                stage="Production",
                archive_existing_versions=True
            )
            
            logger.info(f"✓ Model transitioned to Production stage")
            
            return model_version.version, metrics
            
        except Exception as e:
            logger.error(f"✗ Failed to register model: {str(e)}")
            raise
    
    def download_model_from_s3(self):
        """Download model from S3"""
        logger.info("Downloading model from S3...")
        
        try:
            # Find the latest model
            prefix = f"banks/{self.bank_id}/models/"
            response = self.s3_client.list_objects_v2(
                Bucket=self.s3_bucket,
                Prefix=prefix
            )
            
            if 'Contents' not in response:
                raise ValueError("No models found in S3")
            
            # Get the latest model.pkl file
            model_files = [obj for obj in response['Contents'] if obj['Key'].endswith('model.pkl')]
            if not model_files:
                raise ValueError("No model.pkl files found")
            
            latest_model = sorted(model_files, key=lambda x: x['LastModified'])[-1]
            model_s3_key = latest_model['Key']
            
            local_model_path = '/tmp/model.pkl'
            self.s3_client.download_file(
                self.s3_bucket,
                model_s3_key,
                local_model_path
            )
            
            logger.info(f"✓ Downloaded model from s3://{self.s3_bucket}/{model_s3_key}")
            
            # Load model
            with open(local_model_path, 'rb') as f:
                model = pickle.load(f)
            
            logger.info("✓ Model loaded successfully")
            return model
            
        except Exception as e:
            logger.error(f"✗ Failed to download model: {str(e)}")
            raise
    
    def save_to_bentoml(self, model, metrics):
        """Save model to BentoML"""
        logger.info("=" * 60)
        logger.info("SAVING MODEL TO BENTOML")
        logger.info("=" * 60)
        
        try:
            # Save model to BentoML
            bento_model = bentoml.sklearn.save_model(
                self.model_name,
                model,
                labels={
                    "bank_id": self.bank_id,
                    "mlflow_run_id": self.mlflow_run_id,
                    "framework": "xgboost",
                    "stage": "production"
                },
                metadata={
                    "accuracy": metrics.get('accuracy', 0),
                    "precision": metrics.get('precision', 0),
                    "recall": metrics.get('recall', 0),
                    "f1_score": metrics.get('f1_score', 0),
                    "roc_auc": metrics.get('roc_auc', 0),
                    "created_at": datetime.utcnow().isoformat()
                }
            )
            
            logger.info(f"✓ Model saved to BentoML: {bento_model.tag}")
            logger.info(f"✓ BentoML Model Path: {bento_model.path}")
            
            return str(bento_model.tag)
            
        except Exception as e:
            logger.error(f"✗ Failed to save to BentoML: {str(e)}")
            raise
    
    def send_webhook_to_spring_boot(self, model_version, bento_tag, metrics):
        """Send webhook notification to Spring Boot backend"""
        logger.info("=" * 60)
        logger.info("SENDING WEBHOOK TO SPRING BOOT")
        logger.info("=" * 60)
        
        webhook_url = f"{self.spring_boot_url}/api/training/webhook"
        
        payload = {
            "job_id": self.job_id,
            "bank_id": self.bank_id,
            "status": "COMPLETED",
            "mlflow_run_id": self.mlflow_run_id,
            "model_version": model_version,
            "bento_tag": bento_tag,
            "metrics": {
                "accuracy": metrics.get('accuracy', 0),
                "precision": metrics.get('precision', 0),
                "recall": metrics.get('recall', 0),
                "f1_score": metrics.get('f1_score', 0),
                "roc_auc": metrics.get('roc_auc', 0)
            },
            "completed_at": datetime.utcnow().isoformat()
        }
        
        try:
            logger.info(f"Webhook URL: {webhook_url}")
            logger.info(f"Payload: {json.dumps(payload, indent=2)}")
            
            response = requests.post(
                webhook_url,
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            response.raise_for_status()
            
            logger.info(f"✓ Webhook sent successfully")
            logger.info(f"✓ Response status: {response.status_code}")
            logger.info(f"✓ Response body: {response.text}")
            
        except requests.exceptions.RequestException as e:
            logger.warning(f"⚠️  Webhook failed (non-fatal): {str(e)}")
            # Don't raise - webhook failure shouldn't fail the entire registration
    
    def save_registration_report(self, model_version, bento_tag, metrics):
        """Save registration report to S3"""
        logger.info("Saving registration report...")
        
        registration_data = {
            'bank_id': self.bank_id,
            'job_id': self.job_id,
            'mlflow_run_id': self.mlflow_run_id,
            'model_name': self.model_name,
            'model_version': model_version,
            'bento_tag': bento_tag,
            'stage': 'Production',
            'timestamp': datetime.utcnow().isoformat(),
            'metrics': metrics,
            'status': 'SUCCESS'
        }
        
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        report_s3_key = f"banks/{self.bank_id}/registration/report_{timestamp}.json"
        
        try:
            self.s3_client.put_object(
                Bucket=self.s3_bucket,
                Key=report_s3_key,
                Body=json.dumps(registration_data, indent=2),
                ContentType='application/json'
            )
            logger.info(f"✓ Registration report saved to s3://{self.s3_bucket}/{report_s3_key}")
            
        except Exception as e:
            logger.error(f"Failed to save report: {str(e)}")
            raise

def main():
    if len(sys.argv) != 8:
        logger.error("Usage: python registration.py <bank_id> <s3_bucket> <mlflow_run_id> <approved> <mlflow_tracking_uri> <spring_boot_url> <job_id>")
        sys.exit(1)
    
    bank_id = sys.argv[1]
    s3_bucket = sys.argv[2]
    mlflow_run_id = sys.argv[3]
    approved = sys.argv[4]
    mlflow_tracking_uri = sys.argv[5]
    spring_boot_url = sys.argv[6]
    job_id = sys.argv[7]
    
    logger.info(f"Starting registration for bank: {bank_id}")
    logger.info(f"Job ID: {job_id}")
    logger.info(f"Approved: {approved}")
    
    # Check if model was approved
    if approved.lower() != 'true':
        logger.warning("=" * 60)
        logger.warning("❌ MODEL NOT APPROVED - Skipping registration")
        logger.warning("=" * 60)
        sys.exit(0)
    
    try:
        registrar = ModelRegistrar(
            bank_id, s3_bucket, mlflow_run_id, approved, 
            mlflow_tracking_uri, spring_boot_url, job_id
        )
        
        # Setup MLflow
        registrar.setup_mlflow()
        
        # Register model in MLflow
        model_version, metrics = registrar.register_model_in_mlflow()
        
        # Download model from S3
        model = registrar.download_model_from_s3()
        
        # Save to BentoML
        bento_tag = registrar.save_to_bentoml(model, metrics)
        
        # Send webhook to Spring Boot
        registrar.send_webhook_to_spring_boot(model_version, bento_tag, metrics)
        
        # Save registration report
        registrar.save_registration_report(model_version, bento_tag, metrics)
        
        logger.info("=" * 60)
        logger.info("🎉 REGISTRATION COMPLETED SUCCESSFULLY!")
        logger.info("=" * 60)
        sys.exit(0)
        
    except Exception as e:
        logger.error(f"❌ Fatal error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()

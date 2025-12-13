import sys
import json
import logging
import pickle
import os
import numpy as np
import boto3
from datetime import datetime
from pathlib import Path
import xgboost as xgb
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score, confusion_matrix,
    classification_report
)
import mlflow
import mlflow.xgboost

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ModelTrainer:
    def __init__(self, bank_id: str, s3_bucket: str, data_path: str, mlflow_tracking_uri: str):
        self.bank_id = bank_id
        self.s3_bucket = s3_bucket
        self.data_path = data_path
        self.mlflow_tracking_uri = mlflow_tracking_uri
        self.s3_client = boto3.client('s3')
        self.model = None
        self.run_id = None
        
    def download_processed_data(self):
        """Download preprocessed data from S3"""
        logger.info(f"Downloading processed data from S3...")
        
        data_s3_key = f"{self.data_path}/processed_data.npz"
        local_data_path = '/tmp/processed_data.npz'
        
        try:
            self.s3_client.download_file(
                self.s3_bucket,
                data_s3_key,
                local_data_path
            )
            logger.info(f"✓ Downloaded data from s3://{self.s3_bucket}/{data_s3_key}")
            
            # Load data
            data = np.load(local_data_path)
            X_train = data['X_train']
            X_test = data['X_test']
            y_train = data['y_train']
            y_test = data['y_test']
            
            logger.info(f"✓ Loaded training data: {X_train.shape}")
            logger.info(f"✓ Loaded test data: {X_test.shape}")
            
            return X_train, X_test, y_train, y_test
            
        except Exception as e:
            logger.error(f"✗ Failed to download data: {str(e)}")
            raise
    
    def setup_mlflow(self):
        """Setup MLflow tracking"""
        logger.info(f"Setting up MLflow tracking...")
        logger.info(f"MLflow Tracking URI: {self.mlflow_tracking_uri}")
        
        mlflow.set_tracking_uri(self.mlflow_tracking_uri)
        
        # Create or get experiment
        experiment_name = f"{self.bank_id}_credit_risk"
        
        try:
            experiment = mlflow.get_experiment_by_name(experiment_name)
            if experiment is None:
                experiment_id = mlflow.create_experiment(experiment_name)
                logger.info(f"✓ Created new experiment: {experiment_name} (ID: {experiment_id})")
            else:
                experiment_id = experiment.experiment_id
                logger.info(f"✓ Using existing experiment: {experiment_name} (ID: {experiment_id})")
            
            mlflow.set_experiment(experiment_name)
            
        except Exception as e:
            logger.error(f"✗ MLflow setup failed: {str(e)}")
            raise
    
    def train_model(self, X_train, y_train):
        """Train XGBoost model"""
        logger.info("=" * 60)
        logger.info("STARTING MODEL TRAINING")
        logger.info("=" * 60)
        
        # Define hyperparameters
        params = {
            'max_depth': 8,
            'learning_rate': 0.03,
            'n_estimators': 300,
            'objective': 'binary:logistic',
            'eval_metric': 'aucpr',
            'random_state': 42,
            'n_jobs': -1,
            'scale_pos_weight': 1  # Will be calculated based on class distribution
        }
        
        # Calculate scale_pos_weight for imbalanced data
        neg_count = sum(y_train == 0)
        pos_count = sum(y_train == 1)
        scale_pos_weight = neg_count / pos_count if pos_count > 0 else 1
        params['scale_pos_weight'] = scale_pos_weight
        
        logger.info(f"Training with parameters:")
        for key, value in params.items():
            logger.info(f"  {key}: {value}")
        
        # Train model
        logger.info("Training XGBoost classifier...")
        self.model = xgb.XGBClassifier(**params)
        self.model.fit(X_train, y_train)
        
        logger.info("✓ Model training completed")
        
        return params
    
    def evaluate_model(self, X_test, y_test):
        """Evaluate model on test set"""
        logger.info("Evaluating model on test set...")
        
        # Make predictions
        y_pred = self.model.predict(X_test)
        y_pred_proba = self.model.predict_proba(X_test)[:, 1]
        
        # Calculate metrics
        metrics = {
            'accuracy': float(accuracy_score(y_test, y_pred)),
            'precision': float(precision_score(y_test, y_pred, zero_division=0)),
            'recall': float(recall_score(y_test, y_pred, zero_division=0)),
            'f1_score': float(f1_score(y_test, y_pred, zero_division=0)),
            'roc_auc': float(roc_auc_score(y_test, y_pred_proba)),
            'avg_precision': float(average_precision_score(y_test, y_pred_proba))
        }
        
        # Confusion matrix
        cm = confusion_matrix(y_test, y_pred)
        metrics['confusion_matrix'] = {
            'true_negatives': int(cm[0][0]),
            'false_positives': int(cm[0][1]),
            'false_negatives': int(cm[1][0]),
            'true_positives': int(cm[1][1])
        }
        
        # Log metrics
        logger.info("=" * 60)
        logger.info("MODEL EVALUATION RESULTS")
        logger.info("=" * 60)
        logger.info(f"Accuracy:       {metrics['accuracy']:.4f}")
        logger.info(f"Precision:      {metrics['precision']:.4f}")
        logger.info(f"Recall:         {metrics['recall']:.4f}")
        logger.info(f"F1 Score:       {metrics['f1_score']:.4f}")
        logger.info(f"ROC-AUC:        {metrics['roc_auc']:.4f}")
        logger.info(f"Avg Precision:  {metrics['avg_precision']:.4f}")
        logger.info("=" * 60)
        logger.info("Confusion Matrix:")
        logger.info(f"  TN: {metrics['confusion_matrix']['true_negatives']:<6} FP: {metrics['confusion_matrix']['false_positives']}")
        logger.info(f"  FN: {metrics['confusion_matrix']['false_negatives']:<6} TP: {metrics['confusion_matrix']['true_positives']}")
        logger.info("=" * 60)
        
        return metrics
    
    def log_to_mlflow(self, params, metrics):
        """Log parameters, metrics, and model to MLflow"""
        logger.info("Logging to MLflow...")
        
        with mlflow.start_run() as run:
            self.run_id = run.info.run_id
            logger.info(f"MLflow Run ID: {self.run_id}")
            
            # Log parameters
            mlflow.log_params(params)
            
            # Log metrics
            mlflow.log_metrics({
                'accuracy': metrics['accuracy'],
                'precision': metrics['precision'],
                'recall': metrics['recall'],
                'f1_score': metrics['f1_score'],
                'roc_auc': metrics['roc_auc'],
                'avg_precision': metrics['avg_precision']
            })
            
            # Log confusion matrix as metrics
            mlflow.log_metrics({
                'true_negatives': metrics['confusion_matrix']['true_negatives'],
                'false_positives': metrics['confusion_matrix']['false_positives'],
                'false_negatives': metrics['confusion_matrix']['false_negatives'],
                'true_positives': metrics['confusion_matrix']['true_positives']
            })
            
            # Log model
            mlflow.xgboost.log_model(
                self.model,
                "model",
                registered_model_name=None  # We'll register in the registration step
            )
            
            # Log additional metadata
            mlflow.set_tags({
                'bank_id': self.bank_id,
                'model_type': 'xgboost',
                'pipeline_stage': 'training'
            })
            
            logger.info("✓ Successfully logged to MLflow")
    
    def save_model_to_s3(self, metrics):
        """Save model and metrics to S3"""
        logger.info("Saving model and metrics to S3...")
        
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        base_path = f"banks/{self.bank_id}/models/{timestamp}"
        
        # Save model
        model_path = '/tmp/model.pkl'
        with open(model_path, 'wb') as f:
            pickle.dump(self.model, f)
        
        model_s3_key = f"{base_path}/model.pkl"
        self.s3_client.upload_file(model_path, self.s3_bucket, model_s3_key)
        logger.info(f"✓ Model saved to s3://{self.s3_bucket}/{model_s3_key}")
        
        # Save metrics
        metrics_data = {
            'bank_id': self.bank_id,
            'mlflow_run_id': self.run_id,
            'timestamp': datetime.utcnow().isoformat(),
            'metrics': metrics
        }
        
        metrics_s3_key = f"{base_path}/metrics.json"
        self.s3_client.put_object(
            Bucket=self.s3_bucket,
            Key=metrics_s3_key,
            Body=json.dumps(metrics_data, indent=2),
            ContentType='application/json'
        )
        logger.info(f"✓ Metrics saved to s3://{self.s3_bucket}/{metrics_s3_key}")
        
        # Save run_id and metrics for Argo
        with open('/tmp/mlflow_run_id.txt', 'w') as f:
            f.write(self.run_id)
        
        with open('/tmp/metrics.json', 'w') as f:
            json.dump(metrics, f)
        
        logger.info(f"✓ Run ID and metrics saved for Argo")

def main():
    if len(sys.argv) != 5:
        logger.error("Usage: python training.py <bank_id> <s3_bucket> <data_path> <mlflow_tracking_uri>")
        sys.exit(1)
    
    bank_id = sys.argv[1]
    s3_bucket = sys.argv[2]
    data_path = sys.argv[3]
    mlflow_tracking_uri = sys.argv[4]
    
    logger.info(f"Starting training for bank: {bank_id}")
    
    try:
        trainer = ModelTrainer(bank_id, s3_bucket, data_path, mlflow_tracking_uri)
        
        # Download processed data
        X_train, X_test, y_train, y_test = trainer.download_processed_data()
        
        # Setup MLflow
        trainer.setup_mlflow()
        
        # Train model
        params = trainer.train_model(X_train, y_train)
        
        # Evaluate model
        metrics = trainer.evaluate_model(X_test, y_test)
        
        # Log to MLflow
        trainer.log_to_mlflow(params, metrics)
        
        # Save to S3
        trainer.save_model_to_s3(metrics)
        
        logger.info("🎉 Training completed successfully!")
        sys.exit(0)
        
    except Exception as e:
        logger.error(f"❌ Fatal error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()

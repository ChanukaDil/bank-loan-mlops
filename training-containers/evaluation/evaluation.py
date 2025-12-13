import sys
import json
import logging
import boto3
from datetime import datetime
import mlflow

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ModelEvaluator:
    def __init__(self, bank_id: str, s3_bucket: str, mlflow_run_id: str, mlflow_tracking_uri: str):
        self.bank_id = bank_id
        self.s3_bucket = s3_bucket
        self.mlflow_run_id = mlflow_run_id
        self.mlflow_tracking_uri = mlflow_tracking_uri
        self.s3_client = boto3.client('s3')
        
        # Define quality thresholds
        self.thresholds = {
            'recall': 0.65,      # Catch at least 65% of defaults
            'precision': 0.50,   # 50% of flagged loans are actual defaults
            'roc_auc': 0.70      # Overall discriminative ability
        }
    
    def setup_mlflow(self):
        """Setup MLflow connection"""
        logger.info(f"Setting up MLflow connection...")
        logger.info(f"MLflow Tracking URI: {self.mlflow_tracking_uri}")
        mlflow.set_tracking_uri(self.mlflow_tracking_uri)
        logger.info("✓ MLflow connected")
    
    def get_run_metrics(self):
        """Retrieve metrics from MLflow run"""
        logger.info(f"Retrieving metrics for run: {self.mlflow_run_id}")
        
        try:
            run = mlflow.get_run(self.mlflow_run_id)
            metrics = run.data.metrics
            
            logger.info("Retrieved metrics:")
            logger.info(f"  Accuracy:  {metrics.get('accuracy', 0):.4f}")
            logger.info(f"  Precision: {metrics.get('precision', 0):.4f}")
            logger.info(f"  Recall:    {metrics.get('recall', 0):.4f}")
            logger.info(f"  F1 Score:  {metrics.get('f1_score', 0):.4f}")
            logger.info(f"  ROC-AUC:   {metrics.get('roc_auc', 0):.4f}")
            
            return metrics
            
        except Exception as e:
            logger.error(f"✗ Failed to retrieve metrics: {str(e)}")
            raise
    
    def evaluate_against_thresholds(self, metrics):
        """Check metrics against quality thresholds"""
        logger.info("=" * 60)
        logger.info("EVALUATING AGAINST QUALITY THRESHOLDS")
        logger.info("=" * 60)
        
        evaluation_results = {
            'bank_id': self.bank_id,
            'mlflow_run_id': self.mlflow_run_id,
            'timestamp': datetime.utcnow().isoformat(),
            'thresholds': self.thresholds,
            'actual_metrics': {
                'recall': metrics.get('recall', 0),
                'precision': metrics.get('precision', 0),
                'roc_auc': metrics.get('roc_auc', 0),
                'accuracy': metrics.get('accuracy', 0),
                'f1_score': metrics.get('f1_score', 0)
            },
            'threshold_checks': {},
            'approved': False
        }
        
        checks = []
        
        # Check 1: Recall >= 0.65
        recall = metrics.get('recall', 0)
        recall_pass = recall >= self.thresholds['recall']
        evaluation_results['threshold_checks']['recall'] = {
            'passed': recall_pass,
            'actual': recall,
            'required': self.thresholds['recall'],
            'difference': recall - self.thresholds['recall']
        }
        checks.append(recall_pass)
        logger.info(f"Recall Check:    {'✓ PASS' if recall_pass else '✗ FAIL'} ({recall:.4f} vs {self.thresholds['recall']:.4f})")
        
        # Check 2: Precision >= 0.50
        precision = metrics.get('precision', 0)
        precision_pass = precision >= self.thresholds['precision']
        evaluation_results['threshold_checks']['precision'] = {
            'passed': precision_pass,
            'actual': precision,
            'required': self.thresholds['precision'],
            'difference': precision - self.thresholds['precision']
        }
        checks.append(precision_pass)
        logger.info(f"Precision Check: {'✓ PASS' if precision_pass else '✗ FAIL'} ({precision:.4f} vs {self.thresholds['precision']:.4f})")
        
        # Check 3: ROC-AUC >= 0.70
        roc_auc = metrics.get('roc_auc', 0)
        roc_auc_pass = roc_auc >= self.thresholds['roc_auc']
        evaluation_results['threshold_checks']['roc_auc'] = {
            'passed': roc_auc_pass,
            'actual': roc_auc,
            'required': self.thresholds['roc_auc'],
            'difference': roc_auc - self.thresholds['roc_auc']
        }
        checks.append(roc_auc_pass)
        logger.info(f"ROC-AUC Check:   {'✓ PASS' if roc_auc_pass else '✗ FAIL'} ({roc_auc:.4f} vs {self.thresholds['roc_auc']:.4f})")
        
        # Overall approval
        evaluation_results['approved'] = all(checks)
        evaluation_results['passed_checks'] = sum(checks)
        evaluation_results['total_checks'] = len(checks)
        
        logger.info("=" * 60)
        if evaluation_results['approved']:
            logger.info("✅ MODEL APPROVED - All quality thresholds met!")
        else:
            logger.info("❌ MODEL REJECTED - Quality thresholds not met")
            logger.info(f"Passed {evaluation_results['passed_checks']}/{evaluation_results['total_checks']} checks")
        logger.info("=" * 60)
        
        return evaluation_results
    
    def save_evaluation_report(self, evaluation_results):
        """Save evaluation report to S3"""
        logger.info("Saving evaluation report...")
        
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        report_s3_key = f"banks/{self.bank_id}/evaluation/report_{timestamp}.json"
        
        try:
            self.s3_client.put_object(
                Bucket=self.s3_bucket,
                Key=report_s3_key,
                Body=json.dumps(evaluation_results, indent=2),
                ContentType='application/json'
            )
            logger.info(f"✓ Evaluation report saved to s3://{self.s3_bucket}/{report_s3_key}")
            
            # Save approval status for Argo
            with open('/tmp/approved.txt', 'w') as f:
                f.write(str(evaluation_results['approved']).lower())
            logger.info(f"✓ Approval status saved for Argo: {evaluation_results['approved']}")
            
        except Exception as e:
            logger.error(f"Failed to save report: {str(e)}")
            raise

def main():
    if len(sys.argv) != 5:
        logger.error("Usage: python evaluation.py <bank_id> <s3_bucket> <mlflow_run_id> <mlflow_tracking_uri>")
        sys.exit(1)
    
    bank_id = sys.argv[1]
    s3_bucket = sys.argv[2]
    mlflow_run_id = sys.argv[3]
    mlflow_tracking_uri = sys.argv[4]
    
    logger.info(f"Starting evaluation for bank: {bank_id}")
    logger.info(f"MLflow Run ID: {mlflow_run_id}")
    
    try:
        evaluator = ModelEvaluator(bank_id, s3_bucket, mlflow_run_id, mlflow_tracking_uri)
        
        # Setup MLflow
        evaluator.setup_mlflow()
        
        # Get metrics from MLflow
        metrics = evaluator.get_run_metrics()
        
        # Evaluate against thresholds
        evaluation_results = evaluator.evaluate_against_thresholds(metrics)
        
        # Save evaluation report
        evaluator.save_evaluation_report(evaluation_results)
        
        if evaluation_results['approved']:
            logger.info("🎉 Evaluation completed - Model APPROVED!")
            sys.exit(0)
        else:
            logger.info("⚠️  Evaluation completed - Model REJECTED")
            sys.exit(0)  # Exit 0 so workflow continues but registration step won't run
        
    except Exception as e:
        logger.error(f"❌ Fatal error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()

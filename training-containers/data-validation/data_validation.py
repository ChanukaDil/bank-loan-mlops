import sys
import json
import logging
import pandas as pd
import boto3
from datetime import datetime
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DataValidator:
    def __init__(self, bank_id: str, s3_bucket: str, s3_key: str):
        self.bank_id = bank_id
        self.s3_bucket = s3_bucket
        self.s3_key = s3_key
        self.s3_client = boto3.client('s3')
        self.local_path = '/tmp/data.csv'
        
    def download_from_s3(self):
        """Download CSV from S3"""
        logger.info(f"Downloading {self.s3_key} from bucket {self.s3_bucket}")
        try:
            self.s3_client.download_file(
                self.s3_bucket,
                self.s3_key,
                self.local_path
            )
            logger.info("✓ Download successful")
        except Exception as e:
            logger.error(f"✗ Download failed: {str(e)}")
            raise
    
    def validate_data(self) -> dict:
        """Perform comprehensive data validation"""
        logger.info("Starting data validation...")
        
        try:
            df = pd.read_csv(self.local_path)
            logger.info(f"Loaded dataset: {df.shape[0]} rows, {df.shape[1]} columns")
            
            validation_results = {
                'bank_id': self.bank_id,
                'timestamp': datetime.utcnow().isoformat(),
                'total_rows': int(df.shape[0]),
                'total_columns': int(df.shape[1]),
                'checks': {},
                'is_valid': True,
                'quality_score': 0.0
            }
            
            # Check 1: Minimum row count
            min_rows = 100
            row_check = df.shape[0] >= min_rows
            validation_results['checks']['min_rows'] = {
                'passed': row_check,
                'actual': int(df.shape[0]),
                'required': min_rows
            }
            logger.info(f"Row count check: {'✓ PASS' if row_check else '✗ FAIL'} ({df.shape[0]} rows)")
            
            # Check 2: Required columns
            required_columns = ['loan_status', 'loan_amnt', 'int_rate', 'annual_inc']
            missing_columns = [col for col in required_columns if col not in df.columns]
            columns_check = len(missing_columns) == 0
            validation_results['checks']['required_columns'] = {
                'passed': columns_check,
                'missing': missing_columns
            }
            logger.info(f"Required columns check: {'✓ PASS' if columns_check else '✗ FAIL'}")
            if missing_columns:
                logger.warning(f"Missing columns: {missing_columns}")
            
            # Check 3: No completely empty columns
            empty_columns = df.columns[df.isna().all()].tolist()
            empty_check = len(empty_columns) == 0
            validation_results['checks']['no_empty_columns'] = {
                'passed': empty_check,
                'empty_columns': empty_columns
            }
            logger.info(f"Empty columns check: {'✓ PASS' if empty_check else '✗ FAIL'}")
            
            # Check 4: Missing value percentage
            missing_pct = (df.isna().sum() / len(df) * 100).to_dict()
            high_missing = {k: v for k, v in missing_pct.items() if v > 80}
            missing_check = len(high_missing) == 0
            validation_results['checks']['missing_values'] = {
                'passed': missing_check,
                'columns_over_80pct_missing': list(high_missing.keys())
            }
            logger.info(f"Missing values check: {'✓ PASS' if missing_check else '✗ FAIL'}")
            
            # Check 5: Target variable exists and has valid values
            if 'loan_status' in df.columns:
                unique_targets = df['loan_status'].unique().tolist()
                target_check = len(unique_targets) >= 2
                validation_results['checks']['target_variable'] = {
                    'passed': target_check,
                    'unique_values': len(unique_targets),
                    'values': [str(v) for v in unique_targets[:10]]  # First 10
                }
                logger.info(f"Target variable check: {'✓ PASS' if target_check else '✗ FAIL'}")
            else:
                target_check = False
                validation_results['checks']['target_variable'] = {
                    'passed': False,
                    'error': 'loan_status column not found'
                }
            
            # Overall validation status
            all_checks = [
                row_check,
                columns_check,
                empty_check,
                missing_check,
                target_check
            ]
            validation_results['is_valid'] = all(all_checks)
            validation_results['quality_score'] = sum(all_checks) / len(all_checks) * 100
            
            # Log summary
            logger.info("=" * 60)
            logger.info(f"VALIDATION SUMMARY")
            logger.info(f"Overall Status: {'✓ VALID' if validation_results['is_valid'] else '✗ INVALID'}")
            logger.info(f"Quality Score: {validation_results['quality_score']:.1f}%")
            logger.info(f"Passed Checks: {sum(all_checks)}/{len(all_checks)}")
            logger.info("=" * 60)
            
            return validation_results
            
        except Exception as e:
            logger.error(f"Validation failed with error: {str(e)}")
            raise
    
    def save_report(self, validation_results: dict):
        """Save validation report to S3"""
        report_key = f"banks/{self.bank_id}/validation/report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
        
        try:
            self.s3_client.put_object(
                Bucket=self.s3_bucket,
                Key=report_key,
                Body=json.dumps(validation_results, indent=2),
                ContentType='application/json'
            )
            logger.info(f"✓ Validation report saved to s3://{self.s3_bucket}/{report_key}")
            
            # Save validation status for Argo
            with open('/tmp/is_valid.txt', 'w') as f:
                f.write(str(validation_results['is_valid']).lower())
            logger.info(f"✓ Validation status saved for Argo: {validation_results['is_valid']}")
            
        except Exception as e:
            logger.error(f"Failed to save report: {str(e)}")
            raise

def main():
    if len(sys.argv) != 4:
        logger.error("Usage: python data_validation.py <bank_id> <s3_bucket> <s3_key>")
        sys.exit(1)
    
    bank_id = sys.argv[1]
    s3_bucket = sys.argv[2]
    s3_key = sys.argv[3]
    
    logger.info(f"Starting validation for bank: {bank_id}")
    
    try:
        validator = DataValidator(bank_id, s3_bucket, s3_key)
        validator.download_from_s3()
        results = validator.validate_data()
        validator.save_report(results)
        
        if results['is_valid']:
            logger.info("🎉 Data validation completed successfully!")
            sys.exit(0)
        else:
            logger.error("❌ Data validation failed - data does not meet quality standards")
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"❌ Fatal error: {str(e)}")
        sys.exit(1)

if __name__ == '__main__':
    main()
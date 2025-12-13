import sys
import json
import logging
import pickle
import pandas as pd
import numpy as np
import boto3
from datetime import datetime
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, RobustScaler
from sklearn.impute import SimpleImputer
from imblearn.combine import SMOTETomek

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DataPreprocessor:
    def __init__(self, bank_id: str, s3_bucket: str, s3_key: str):
        self.bank_id = bank_id
        self.s3_bucket = s3_bucket
        self.s3_key = s3_key
        self.s3_client = boto3.client('s3')
        self.local_path = '/tmp/data.csv'
        self.scaler = None
        self.label_encoders = {}
        self.feature_names = []
        
    def download_from_s3(self):
        """Download validated CSV from S3"""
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
    
    def load_and_prepare_data(self):
        """Load data and perform initial preparation"""
        logger.info("Loading and preparing data...")
        
        df = pd.read_csv(self.local_path)
        logger.info(f"Loaded dataset: {df.shape[0]} rows, {df.shape[1]} columns")
        
        # Separate target variable
        if 'loan_status' not in df.columns:
            raise ValueError("Target variable 'loan_status' not found")
        
        # Convert loan_status to binary (0 = good, 1 = default/charged off)
        logger.info("Converting target variable to binary...")
        df['loan_status'] = df['loan_status'].apply(
            lambda x: 1 if str(x).lower() in ['charged off', 'default', 'late'] else 0
        )
        
        y = df['loan_status'].values
        X = df.drop('loan_status', axis=1)
        
        logger.info(f"Target distribution - Class 0: {sum(y==0)}, Class 1: {sum(y==1)}")
        logger.info(f"Class imbalance ratio: {sum(y==0)/sum(y==1):.2f}:1")
        
        return X, y
    
    def handle_missing_values(self, X):
        """Handle missing values using median for numeric, mode for categorical"""
        logger.info("Handling missing values...")
        
        numeric_cols = X.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = X.select_dtypes(include=['object']).columns.tolist()
        
        # Impute numeric columns with median
        if numeric_cols:
            numeric_imputer = SimpleImputer(strategy='median')
            X[numeric_cols] = numeric_imputer.fit_transform(X[numeric_cols])
            logger.info(f"✓ Imputed {len(numeric_cols)} numeric columns with median")
        
        # Impute categorical columns with most frequent
        if categorical_cols:
            categorical_imputer = SimpleImputer(strategy='most_frequent')
            X[categorical_cols] = categorical_imputer.fit_transform(X[categorical_cols])
            logger.info(f"✓ Imputed {len(categorical_cols)} categorical columns with mode")
        
        return X
    
    def encode_categorical_variables(self, X):
        """Encode categorical variables"""
        logger.info("Encoding categorical variables...")
        
        categorical_cols = X.select_dtypes(include=['object']).columns.tolist()
        
        for col in categorical_cols:
            le = LabelEncoder()
            X[col] = le.fit_transform(X[col].astype(str))
            self.label_encoders[col] = le
            logger.info(f"✓ Encoded column: {col} ({len(le.classes_)} classes)")
        
        return X
    
    def scale_features(self, X_train, X_test):
        """Scale features using RobustScaler"""
        logger.info("Scaling features with RobustScaler...")
        
        self.scaler = RobustScaler()
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        logger.info("✓ Features scaled")
        return X_train_scaled, X_test_scaled
    
    def apply_smote_tomek(self, X_train, y_train):
        """Apply SMOTE-Tomek to balance training data"""
        logger.info("Applying SMOTE-Tomek resampling...")
        logger.info(f"Before resampling - Class 0: {sum(y_train==0)}, Class 1: {sum(y_train==1)}")
        
        smote_tomek = SMOTETomek(random_state=42)
        X_train_resampled, y_train_resampled = smote_tomek.fit_resample(X_train, y_train)
        
        logger.info(f"After resampling - Class 0: {sum(y_train_resampled==0)}, Class 1: {sum(y_train_resampled==1)}")
        logger.info("✓ SMOTE-Tomek applied successfully")
        
        return X_train_resampled, y_train_resampled
    
    def preprocess(self):
        """Execute full preprocessing pipeline"""
        logger.info("=" * 60)
        logger.info("STARTING PREPROCESSING PIPELINE")
        logger.info("=" * 60)
        
        # Load data
        X, y = self.load_and_prepare_data()
        
        # Handle missing values
        X = self.handle_missing_values(X)
        
        # Encode categorical variables
        X = self.encode_categorical_variables(X)
        
        # Store feature names
        self.feature_names = X.columns.tolist()
        logger.info(f"Total features: {len(self.feature_names)}")
        
        # Convert to numpy array
        X = X.values
        
        # Train/test split (80/20, stratified)
        logger.info("Splitting data into train/test sets (80/20, stratified)...")
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        logger.info(f"✓ Train set: {X_train.shape[0]} samples")
        logger.info(f"✓ Test set: {X_test.shape[0]} samples")
        
        # Scale features
        X_train_scaled, X_test_scaled = self.scale_features(X_train, X_test)
        
        # Apply SMOTE-Tomek ONLY to training set
        X_train_resampled, y_train_resampled = self.apply_smote_tomek(X_train_scaled, y_train)
        
        logger.info("=" * 60)
        logger.info("PREPROCESSING COMPLETED")
        logger.info("=" * 60)
        
        return X_train_resampled, X_test_scaled, y_train_resampled, y_test
    
    def save_outputs(self, X_train, X_test, y_train, y_test):
        """Save processed data and artifacts to S3"""
        logger.info("Saving preprocessed data and artifacts...")
        
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        base_path = f"banks/{self.bank_id}/preprocessed/{timestamp}"
        
        # Save processed data as npz
        data_path = '/tmp/processed_data.npz'
        np.savez_compressed(
            data_path,
            X_train=X_train,
            X_test=X_test,
            y_train=y_train,
            y_test=y_test
        )
        
        data_s3_key = f"{base_path}/processed_data.npz"
        self.s3_client.upload_file(data_path, self.s3_bucket, data_s3_key)
        logger.info(f"✓ Processed data saved to s3://{self.s3_bucket}/{data_s3_key}")
        
        # Save scaler
        scaler_path = '/tmp/scaler.pkl'
        with open(scaler_path, 'wb') as f:
            pickle.dump(self.scaler, f)
        
        scaler_s3_key = f"{base_path}/scaler.pkl"
        self.s3_client.upload_file(scaler_path, self.s3_bucket, scaler_s3_key)
        logger.info(f"✓ Scaler saved to s3://{self.s3_bucket}/{scaler_s3_key}")
        
        # Save label encoders
        encoders_path = '/tmp/label_encoders.pkl'
        with open(encoders_path, 'wb') as f:
            pickle.dump(self.label_encoders, f)
        
        encoders_s3_key = f"{base_path}/label_encoders.pkl"
        self.s3_client.upload_file(encoders_path, self.s3_bucket, encoders_s3_key)
        logger.info(f"✓ Label encoders saved to s3://{self.s3_bucket}/{encoders_s3_key}")
        
        # Save feature names
        feature_names_data = {
            'feature_names': self.feature_names,
            'n_features': len(self.feature_names),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        feature_names_s3_key = f"{base_path}/feature_names.json"
        self.s3_client.put_object(
            Bucket=self.s3_bucket,
            Key=feature_names_s3_key,
            Body=json.dumps(feature_names_data, indent=2),
            ContentType='application/json'
        )
        logger.info(f"✓ Feature names saved to s3://{self.s3_bucket}/{feature_names_s3_key}")
        
        # Save data path for Argo
        with open('/tmp/data_path.txt', 'w') as f:
            f.write(base_path)
        logger.info(f"✓ Data path saved for Argo: {base_path}")
        
        return base_path

def main():
    if len(sys.argv) != 4:
        logger.error("Usage: python preprocessing.py <bank_id> <s3_bucket> <s3_key>")
        sys.exit(1)
    
    bank_id = sys.argv[1]
    s3_bucket = sys.argv[2]
    s3_key = sys.argv[3]
    
    logger.info(f"Starting preprocessing for bank: {bank_id}")
    
    try:
        preprocessor = DataPreprocessor(bank_id, s3_bucket, s3_key)
        preprocessor.download_from_s3()
        X_train, X_test, y_train, y_test = preprocessor.preprocess()
        data_path = preprocessor.save_outputs(X_train, X_test, y_train, y_test)
        
        logger.info("🎉 Preprocessing completed successfully!")
        logger.info(f"Processed data available at: {data_path}")
        sys.exit(0)
        
    except Exception as e:
        logger.error(f"❌ Fatal error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()

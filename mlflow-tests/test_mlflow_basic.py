"""
Basic MLflow Testing Script
Tests connection, experiment creation, and run logging
"""

import mlflow
import mlflow.sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import time
import os

# Configure AWS and MLflow environment
os.environ['AWS_DEFAULT_REGION'] = 'ap-southeast-1'
os.environ['MLFLOW_S3_ENDPOINT_URL'] = ''  # Use default AWS S3
os.environ['MLFLOW_S3_IGNORE_TLS'] = 'false'

# Configure MLflow tracking URI
MLFLOW_TRACKING_URI = "http://localhost:5000"
mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)

print(f"✓ MLflow Tracking URI set to: {MLFLOW_TRACKING_URI}")
print(f"✓ MLflow Version: {mlflow.__version__}")
print()

# Test 1: Create Experiment
print("=" * 60)
print("TEST 1: Creating Test Experiment")
print("=" * 60)

try:
    experiment_name = "test_experiment_v2"  # New experiment with correct S3 config
    
    # Check if experiment exists
    experiment = mlflow.get_experiment_by_name(experiment_name)
    
    if experiment is None:
        experiment_id = mlflow.create_experiment(
            experiment_name,
            tags={"purpose": "testing", "created_by": "day3_test"}
        )
        print(f"✓ Created experiment: {experiment_name} (ID: {experiment_id})")
    else:
        experiment_id = experiment.experiment_id
        print(f"✓ Experiment already exists: {experiment_name} (ID: {experiment_id})")
    
    mlflow.set_experiment(experiment_name)
    print(f"✓ Set active experiment to: {experiment_name}")
    print()
    
except Exception as e:
    print(f"✗ Error creating experiment: {e}")
    exit(1)

# Test 2: Log a Simple Run
print("=" * 60)
print("TEST 2: Logging a Simple Run")
print("=" * 60)

try:
    with mlflow.start_run(run_name="simple_test_run") as run:
        # Log parameters
        mlflow.log_param("test_param", "test_value")
        mlflow.log_param("environment", "kubernetes")
        mlflow.log_param("day", "day3")
        
        # Log metrics
        mlflow.log_metric("test_metric", 0.95)
        mlflow.log_metric("accuracy", 0.92)
        
        # Log tags
        mlflow.set_tag("model_type", "test")
        mlflow.set_tag("status", "successful")
        
        print(f"✓ Run ID: {run.info.run_id}")
        print(f"✓ Logged parameters and metrics")
        print()
        
except Exception as e:
    print(f"✗ Error logging run: {e}")
    exit(1)

# Test 3: Log a Run with Model Training
print("=" * 60)
print("TEST 3: Training and Logging a Model")
print("=" * 60)

try:
    # Generate synthetic dataset
    X, y = make_classification(
        n_samples=1000,
        n_features=20,
        n_informative=15,
        n_redundant=5,
        random_state=42
    )
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    
    print(f"✓ Generated dataset: {X_train.shape[0]} training samples")
    
    # Start MLflow run
    with mlflow.start_run(run_name="model_training_test") as run:
        # Train model
        print("✓ Training Random Forest model...")
        
        model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42
        )
        
        start_time = time.time()
        model.fit(X_train, y_train)
        training_time = time.time() - start_time
        
        # Make predictions
        y_pred = model.predict(X_test)
        
        # Calculate metrics
        accuracy = accuracy_score(y_test, y_pred)
        precision = precision_score(y_test, y_pred, average='binary')
        recall = recall_score(y_test, y_pred, average='binary')
        f1 = f1_score(y_test, y_pred, average='binary')
        
        # Log parameters
        mlflow.log_param("n_estimators", 100)
        mlflow.log_param("max_depth", 10)
        mlflow.log_param("n_features", X_train.shape[1])
        mlflow.log_param("n_samples", X_train.shape[0])
        
        # Log metrics
        mlflow.log_metric("accuracy", accuracy)
        mlflow.log_metric("precision", precision)
        mlflow.log_metric("recall", recall)
        mlflow.log_metric("f1_score", f1)
        mlflow.log_metric("training_time_seconds", training_time)
        
        # Note: Skipping model artifact logging due to MLflow version mismatch
        # between client (3.6+) and server (2.9.2)
        # Model logging would require upgrading the MLflow server
        
        print(f"✓ Model trained in {training_time:.2f} seconds")
        print(f"✓ Accuracy: {accuracy:.4f}")
        print(f"✓ Precision: {precision:.4f}")
        print(f"✓ Recall: {recall:.4f}")
        print(f"✓ F1 Score: {f1:.4f}")
        print(f"✓ Metrics logged to MLflow")
        print(f"✓ Run ID: {run.info.run_id}")
        print()
        print("Note: Model artifact logging skipped due to version compatibility")
        print("      Consider upgrading MLflow server to v3.6+ for full functionality")
        print()
        
except Exception as e:
    print(f"✗ Error training/logging model: {e}")
    exit(1)

print("=" * 60)
print("ALL TESTS PASSED! ✓")
print("=" * 60)
print()
print("Next steps:")
print("1. Open MLflow UI: http://localhost:5000")
print("2. Navigate to 'test_experiment'")
print("3. View the logged runs")
print("4. Check parameters, metrics, and artifacts")

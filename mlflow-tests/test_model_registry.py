"""
Test MLflow Model Registry
"""

import os
# Disable the new logged models API (incompatible with MLflow server < 3.0)
os.environ["MLFLOW_ENABLE_LOGGED_MODELS"] = "false"

import mlflow
import mlflow.sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from datetime import datetime

# Color codes
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
END = '\033[0m'

def print_header(text):
    print(f"\n{BLUE}{'='*60}{END}")
    print(f"{BLUE}{text}{END}")
    print(f"{BLUE}{'='*60}{END}\n")

def print_success(text):
    print(f"{GREEN}✓ {text}{END}")

def print_error(text):
    print(f"{RED}✗ {text}{END}")

def print_info(text):
    print(f"{YELLOW}ℹ {text}{END}")

# Configure MLflow
MLFLOW_TRACKING_URI = "http://localhost:5000"
mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)

print_header("MODEL REGISTRY TEST")
print_info(f"MLflow URI: {MLFLOW_TRACKING_URI}")
print_info(f"MLflow Version: {mlflow.__version__}")

try:
    # TEST 1: Create and train model
    print_header("TEST 1: Train Model")
    mlflow.set_experiment("commercial_bank_ceylon_credit_risk")
    
    X, y = make_classification(n_samples=1000, n_features=20, random_state=42)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    model = RandomForestClassifier(n_estimators=10, max_depth=5, random_state=42)
    model.fit(X_train, y_train)
    accuracy = model.score(X_test, y_test)
    
    print_success(f"Model trained (Accuracy: {accuracy:.4f})")
    
    # TEST 2: Register model with MLflow Model Registry
    print_header("TEST 2: Register Model")
    
    model_name = "CommercialBankCreditRiskModel"
    
    with mlflow.start_run(run_name=f"registry_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}") as run:
        # Log parameters and metrics
        mlflow.log_param("n_estimators", 10)
        mlflow.log_param("max_depth", 5)
        mlflow.log_metric("test_accuracy", accuracy)
        
        # Log model first without registering
        model_info = mlflow.sklearn.log_model(
            model,
            "model"
        )
        
        print_success(f"Model logged")
        print_info(f"Run ID: {run.info.run_id}")
        print_info(f"Model URI: {model_info.model_uri}")
        
        # Register the model after logging
        model_uri = f"runs:/{run.info.run_id}/model"
        mv = mlflow.register_model(model_uri, model_name)
        
        print_success(f"Model registered as: {model_name}")
        print_info(f"Version: {mv.version}")
    
    # TEST 3: Query Model Registry
    print_header("TEST 3: Query Model Registry")
    
    client = mlflow.tracking.MlflowClient()
    
    # Get registered model
    registered_model = client.get_registered_model(model_name)
    print_success(f"Found registered model: {registered_model.name}")
    print_info(f"  Description: {registered_model.description or 'None'}")
    print_info(f"  Latest versions: {len(registered_model.latest_versions)}")
    
    # Get model versions
    versions = client.search_model_versions(f"name='{model_name}'")
    print_success(f"Found {len(versions)} model version(s)")
    
    for version in versions:
        print_info(f"  Version {version.version}:")
        print_info(f"    Stage: {version.current_stage}")
        print_info(f"    Run ID: {version.run_id}")
        print_info(f"    Status: {version.status}")
    
    # TEST 4: Transition model to staging
    print_header("TEST 4: Transition Model Stage")
    
    latest_version = versions[0].version
    client.transition_model_version_stage(
        name=model_name,
        version=latest_version,
        stage="Staging"
    )
    
    print_success(f"Transitioned version {latest_version} to Staging")
    
    # Verify
    model_version = client.get_model_version(model_name, latest_version)
    print_info(f"Current stage: {model_version.current_stage}")
    
    # TEST 5: Add model description
    print_header("TEST 5: Update Model Metadata")
    
    client.update_registered_model(
        name=model_name,
        description="Credit risk prediction model for Commercial Bank of Ceylon"
    )
    
    client.update_model_version(
        name=model_name,
        version=latest_version,
        description="Random Forest classifier with 10 estimators and max depth of 5"
    )
    
    print_success("Updated model and version descriptions")
    
    # TEST 6: Load model from registry
    print_header("TEST 6: Load Model from Registry")
    
    # Load by stage
    model_uri = f"models:/{model_name}/Staging"
    loaded_model = mlflow.sklearn.load_model(model_uri)
    
    print_success(f"Loaded model from registry: {model_uri}")
    
    # Test prediction
    prediction = loaded_model.predict(X_test[:5])
    print_info(f"Sample predictions: {prediction}")
    
    # FINAL SUMMARY
    print_header("SUMMARY")
    print_success("All Model Registry tests passed! ✓")
    print("\n" + "="*60)
    print("Model Registry Features Verified:")
    print("  ✓ Model registration")
    print("  ✓ Version management")
    print("  ✓ Stage transitions (None -> Staging)")
    print("  ✓ Model and version descriptions")
    print("  ✓ Model loading by stage")
    print("  ✓ Model inference")
    print("="*60)
    
    print("\nNext steps:")
    print("  1. View model in UI: http://localhost:5000/#/models")
    print(f"  2. Model name: {model_name}")
    print("  3. Transition to Production when ready")
    print("  4. Integrate with inference service")
    
except Exception as e:
    print_error(f"Test failed: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

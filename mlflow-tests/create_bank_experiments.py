
import mlflow
from datetime import datetime

# Configure MLflow
MLFLOW_TRACKING_URI = "http://localhost:5000"
mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)

print("=" * 60)
print("CREATING PER-BANK EXPERIMENTS")
print("=" * 60)
print()

# Bank configurations
banks = [
    {
        "name": "Commercial Bank of Ceylon",
        "code": "commercial_bank_ceylon",
        "description": "Credit risk prediction for Commercial Bank of Ceylon",
        "tags": {
            "bank": "commercial_bank_ceylon",
            "country": "Sri Lanka",
            "model_type": "credit_risk",
            "created_date": datetime.now().isoformat()
        }
    },
    {
        "name": "Sampath Bank",
        "code": "sampath_bank",
        "description": "Credit risk prediction for Sampath Bank",
        "tags": {
            "bank": "sampath_bank",
            "country": "Sri Lanka",
            "model_type": "credit_risk",
            "created_date": datetime.now().isoformat()
        }
    },
    {
        "name": "Hatton National Bank",
        "code": "hnb",
        "description": "Credit risk prediction for Hatton National Bank (HNB)",
        "tags": {
            "bank": "hnb",
            "country": "Sri Lanka",
            "model_type": "credit_risk",
            "created_date": datetime.now().isoformat()
        }
    }
]

# Create experiments for each bank
created_experiments = []

for bank in banks:
    experiment_name = f"{bank['code']}_credit_risk"
    
    try:
        # Check if experiment already exists
        experiment = mlflow.get_experiment_by_name(experiment_name)
        
        if experiment is None:
            # Create new experiment
            experiment_id = mlflow.create_experiment(
                name=experiment_name,
                tags=bank['tags']
            )
            
            # Get experiment details
            experiment = mlflow.get_experiment(experiment_id)
            
            print(f"✓ Created experiment: {bank['name']}")
            print(f"  - Experiment Name: {experiment_name}")
            print(f"  - Experiment ID: {experiment_id}")
            print(f"  - Artifact Location: {experiment.artifact_location}")
            
        else:
            experiment_id = experiment.experiment_id
            print(f"✓ Experiment already exists: {bank['name']}")
            print(f"  - Experiment Name: {experiment_name}")
            print(f"  - Experiment ID: {experiment_id}")
        
        created_experiments.append({
            "bank": bank['name'],
            "code": bank['code'],
            "experiment_name": experiment_name,
            "experiment_id": experiment_id
        })
        
        print()
        
    except Exception as e:
        print(f"✗ Error creating experiment for {bank['name']}: {e}")
        print()

print("=" * 60)
print("EXPERIMENT CREATION COMPLETE")
print("=" * 60)
print()
print(f"Total experiments created/verified: {len(created_experiments)}")
print()

# Print summary
print("EXPERIMENT SUMMARY:")
print("-" * 60)
for exp in created_experiments:
    print(f"Bank: {exp['bank']}")
    print(f"  Experiment: {exp['experiment_name']}")
    print(f"  ID: {exp['experiment_id']}")
    print()

# Create a sample run in each experiment to verify
print("=" * 60)
print("CREATING SAMPLE RUNS FOR VERIFICATION")
print("=" * 60)
print()

for exp in created_experiments:
    try:
        mlflow.set_experiment(exp['experiment_name'])
        
        with mlflow.start_run(run_name="initial_setup_verification") as run:
            # Log basic info
            mlflow.log_param("bank", exp['code'])
            mlflow.log_param("setup_stage", "initial")
            mlflow.log_param("status", "active")
            
            mlflow.log_metric("setup_complete", 1.0)
            
            mlflow.set_tag("purpose", "experiment_verification")
            mlflow.set_tag("created_by", "day3_setup")
            
            print(f"✓ Created sample run in: {exp['experiment_name']}")
            print(f"  Run ID: {run.info.run_id}")
            print()
            
    except Exception as e:
        print(f"✗ Error creating sample run: {e}")
        print()

print("=" * 60)
print("✓ ALL BANK EXPERIMENTS READY!")
print("=" * 60)
print()
print("Next steps:")
print("1. Open MLflow UI: http://localhost:5000")
print("2. Verify all experiments are visible")
print("3. Each experiment should have one sample run")
print("4. Ready for ML pipeline integration")

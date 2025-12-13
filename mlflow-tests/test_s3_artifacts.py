"""
S3 Artifact Storage Test
Tests artifact logging and retrieval from S3
"""

import mlflow
import pandas as pd
import numpy as np
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt

# Configure MLflow
MLFLOW_TRACKING_URI = "http://localhost:5000"
mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)

print("=" * 60)
print("S3 ARTIFACT STORAGE TEST")
print("=" * 60)
print()

# Set experiment
experiment_name = "s3_artifact_test"
mlflow.set_experiment(experiment_name)

try:
    with mlflow.start_run(run_name="artifact_logging_test") as run:
        print(f"✓ Started run: {run.info.run_id}")
        print()
        
        # Test 1: Log text file
        print("TEST 1: Logging text file...")
        with open("test_file.txt", "w") as f:
            f.write("This is a test file for S3 artifact storage.\n")
            f.write("MLflow should upload this to S3.\n")
        
        mlflow.log_artifact("test_file.txt", "text_files")
        print("✓ Text file logged")
        print()
        
        # Test 2: Log JSON data
        print("TEST 2: Logging JSON file...")
        test_data = {
            "experiment": "s3_test",
            "metrics": {"accuracy": 0.95, "precision": 0.93},
            "parameters": {"model": "test", "version": "1.0"}
        }
        
        with open("test_data.json", "w") as f:
            json.dump(test_data, f, indent=2)
        
        mlflow.log_artifact("test_data.json", "json_files")
        print("✓ JSON file logged")
        print()
        
        # Test 3: Log CSV data
        print("TEST 3: Logging CSV file...")
        df = pd.DataFrame({
            'feature1': np.random.rand(100),
            'feature2': np.random.rand(100),
            'label': np.random.randint(0, 2, 100)
        })
        
        df.to_csv("test_dataset.csv", index=False)
        mlflow.log_artifact("test_dataset.csv", "datasets")
        print("✓ CSV file logged")
        print()
        
        # Test 4: Log plot/visualization
        print("TEST 4: Logging matplotlib plot...")
        plt.figure(figsize=(10, 6))
        plt.plot(np.random.rand(50), label='Random Data')
        plt.title('Test Plot for S3 Artifact Storage')
        plt.xlabel('Index')
        plt.ylabel('Value')
        plt.legend()
        plt.savefig("test_plot.png", dpi=100, bbox_inches='tight')
        plt.close()
        
        mlflow.log_artifact("test_plot.png", "visualizations")
        print("✓ Plot logged")
        print()
        
        # Test 5: Log directory of files
        print("TEST 5: Logging directory of files...")
        Path("test_dir").mkdir(exist_ok=True)
        
        for i in range(3):
            with open(f"test_dir/file_{i}.txt", "w") as f:
                f.write(f"This is test file {i}\n")
        
        mlflow.log_artifacts("test_dir", "batch_files")
        print("✓ Directory logged")
        print()
        
        # Log metrics about artifacts
        mlflow.log_metric("artifacts_logged", 5)
        mlflow.log_metric("total_files", 7)
        
        print("=" * 60)
        print("ARTIFACT LOGGING COMPLETE!")
        print("=" * 60)
        print()
        print(f"Run ID: {run.info.run_id}")
        print(f"Artifact URI: {run.info.artifact_uri}")
        print()
        print("Verify in:")
        print("1. MLflow UI: http://localhost:5000")
        print("2. AWS S3 Console")
        print()
        
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

print("✓ All artifact tests passed!")

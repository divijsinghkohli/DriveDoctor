#!/usr/bin/env python3
"""
Complete DriveDoctor training pipeline
Generates data, trains model, and prepares for deployment
"""

import os
import sys
import subprocess
import time
from datetime import datetime

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"Error: {e.stderr}")
        return False

def main():
    """Run the complete training pipeline"""
    print("🚀 DriveDoctor Complete Training Pipeline")
    print("=" * 60)
    print(f"Started at: {datetime.now()}")
    print("=" * 60)
    
    # Step 1: Generate training data
    print("\n📊 Step 1: Generating Training Data")
    print("-" * 40)
    if not run_command("python3 scripts/generate_training_data.py", "Generate training data"):
        print("❌ Training data generation failed!")
        return False
    
    # Step 2: Train the model
    print("\n🧠 Step 2: Training ML Model")
    print("-" * 40)
    if not run_command("python3 scripts/train_model.py", "Train ML model"):
        print("❌ Model training failed!")
        return False
    
    # Step 3: Test the trained model
    print("\n🧪 Step 3: Testing Trained Model")
    print("-" * 40)
    if not run_command("python3 -c \"
import sys
sys.path.append('backend')
from backend.models.ssd_health_model import load_model
import numpy as np

# Load trained model
model = load_model('models/ssd_health_model.pth')
print('✅ Model loaded successfully')

# Test prediction
test_data = np.random.rand(100, 10).astype(np.float32)
result = model.predict_health(test_data)
print(f'✅ Prediction test: {result[\"predicted_health\"]} (confidence: {result[\"confidence\"]:.3f})')
\"", "Test trained model"):
        print("❌ Model testing failed!")
        return False
    
    # Step 4: Build Docker images with trained model
    print("\n🐳 Step 4: Building Docker Images")
    print("-" * 40)
    if not run_command("docker-compose build", "Build Docker images"):
        print("❌ Docker build failed!")
        return False
    
    # Step 5: Start the system
    print("\n🚀 Step 5: Starting DriveDoctor System")
    print("-" * 40)
    if not run_command("docker-compose up -d", "Start all services"):
        print("❌ System startup failed!")
        return False
    
    # Step 6: Wait for services to be ready
    print("\n⏳ Step 6: Waiting for Services")
    print("-" * 40)
    print("Waiting for services to start (60 seconds)...")
    time.sleep(60)
    
    # Step 7: Test the running system
    print("\n🧪 Step 7: Testing Running System")
    print("-" * 40)
    if not run_command("python3 test_drivedoctor.py", "Test running system"):
        print("❌ System testing failed!")
        return False
    
    # Step 8: Show access information
    print("\n🎉 Step 8: System Ready!")
    print("-" * 40)
    print("✅ DriveDoctor is now running with a TRAINED ML model!")
    print("\n🌐 Access URLs:")
    print("  📊 Frontend Dashboard: http://localhost:3000")
    print("  🔌 API Endpoints: http://localhost:8000")
    print("  📈 Grafana Monitoring: http://localhost:3001")
    print("  🔧 Jenkins CI/CD: http://localhost:8080")
    print("  📊 Prometheus Metrics: http://localhost:9090")
    print("\n🧠 ML Model Status:")
    print("  ✅ Model trained on realistic SSD data")
    print("  ✅ 1000+ drives with health labels")
    print("  ✅ CNN + LSTM + Attention architecture")
    print("  ✅ Real-time health predictions")
    print("\n📊 Test the system:")
    print("  curl http://localhost:8000/health")
    print("  python3 test_drivedoctor.py")
    
    print(f"\n🎯 Training pipeline completed at: {datetime.now()}")
    return True

if __name__ == "__main__":
    success = main()
    if success:
        print("\n🎉 SUCCESS: DriveDoctor is fully trained and running!")
    else:
        print("\n❌ FAILED: Training pipeline encountered errors")
        sys.exit(1)

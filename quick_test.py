#!/usr/bin/env python3
"""
Quick DriveDoctor Test - No Global Dependencies
Tests core functionality using Docker containers
"""

import subprocess
import sys
import time
import os

def run_docker_test(test_name, command):
    """Run a test in Docker container"""
    print(f"🔍 {test_name}...")
    
    try:
        result = subprocess.run([
            "docker", "run", "--rm", "--network", "host",
            "-v", f"{os.getcwd()}:/app", "-w", "/app",
            "python:3.11-slim", "bash", "-c", command
        ], capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print(f"✅ {test_name}: SUCCESS")
            if result.stdout.strip():
                print(f"   Output: {result.stdout.strip()}")
            return True
        else:
            print(f"❌ {test_name}: FAILED")
            if result.stderr.strip():
                print(f"   Error: {result.stderr.strip()}")
            return False
    except subprocess.TimeoutExpired:
        print(f"⏰ {test_name}: TIMEOUT")
        return False
    except Exception as e:
        print(f"❌ {test_name}: ERROR - {e}")
        return False

def main():
    print("🧪 DriveDoctor Quick Test")
    print("=" * 40)
    print("Testing with Docker containers only...")
    print("No global dependencies will be installed!")
    print("=" * 40)
    
    tests = [
        ("Python Dependencies", """
            pip install torch numpy pandas fastapi uvicorn requests --quiet &&
            python -c 'import torch, numpy, pandas, fastapi; print("All imports successful!")'
        """),
        
        ("ML Model Creation", """
            pip install torch numpy pandas --quiet &&
            python -c '
import sys
sys.path.append("backend")
from backend.models.ssd_health_model import create_model
import numpy as np
model = create_model()
print("Model created successfully!")
print(f"Model parameters: {sum(p.numel() for p in model.parameters())}")
'
        """),
        
        ("ML Model Prediction", """
            pip install torch numpy pandas --quiet &&
            python -c '
import sys
sys.path.append("backend")
from backend.models.ssd_health_model import create_model
import numpy as np
model = create_model()
test_data = np.random.rand(100, 10).astype(np.float32)
result = model.predict_health(test_data)
print(f"Prediction: {result[\"predicted_health\"]}")
print(f"Confidence: {result[\"confidence\"]:.3f}")
'
        """),
        
        ("API Code Validation", """
            pip install fastapi uvicorn pydantic --quiet &&
            python -c '
import sys
sys.path.append("backend")
from backend.api.main import app
from backend.api.models import TelemetryRequest
print("API code validation successful!")
'
        """),
        
        ("Database Schema", """
            pip install asyncpg --quiet &&
            python -c '
import sys
sys.path.append("backend")
from backend.database.schema import *
print("Database schema validation successful!")
'
        """),
        
        ("Frontend Dependencies", """
            cd frontend &&
            npm install --silent &&
            echo "Frontend dependencies installed!"
        """),
    ]
    
    results = []
    for test_name, command in tests:
        success = run_docker_test(test_name, command)
        results.append((test_name, success))
        time.sleep(1)  # Brief pause between tests
    
    # Summary
    print("\n" + "=" * 40)
    print("📊 TEST SUMMARY")
    print("=" * 40)
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All core tests passed!")
        print("DriveDoctor components are working correctly.")
        print("\nNext steps:")
        print("1. Start Docker Desktop")
        print("2. Run: make quick-start")
        print("3. Run: python3 test_drivedoctor.py")
    else:
        print(f"\n⚠️  {total - passed} tests failed.")
        print("Check the error messages above for details.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

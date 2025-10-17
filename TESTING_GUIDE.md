# 🧪 DriveDoctor Testing Guide

**Complete testing without installing anything globally on your system!**

## 🚀 Quick Start Testing

### **Option 1: Quick Component Test (Recommended)**
```bash
# Test core components in Docker containers
python3 quick_test.py
```

### **Option 2: Comprehensive Test Suite**
```bash
# Run full test suite in Docker
./test_commands.sh
```

### **Option 3: Full System Test**
```bash
# Start the complete system and test everything
make quick-start
python3 test_drivedoctor.py
```

## 📋 Testing Levels

### **Level 1: Component Testing (No Docker Required)**
Tests individual components in isolation:

```bash
# Test ML model
python3 quick_test.py
```

**What it tests:**
- ✅ Python dependencies installation
- ✅ ML model creation and prediction
- ✅ API code validation
- ✅ Database schema validation
- ✅ Frontend dependencies

### **Level 2: Docker Build Testing**
Tests Docker image builds:

```bash
# Test Docker builds
./test_commands.sh
```

**What it tests:**
- ✅ Backend Docker build
- ✅ Frontend Docker build
- ✅ Simulator Docker build
- ✅ Docker Compose configuration
- ✅ Unit tests in containers
- ✅ Integration tests in containers
- ✅ Performance tests in containers

### **Level 3: Full System Testing**
Tests the complete running system:

```bash
# Start everything and test
make quick-start
python3 test_drivedoctor.py
```

**What it tests:**
- ✅ API health endpoints
- ✅ Telemetry data ingestion
- ✅ Health prediction API
- ✅ Drive status endpoints
- ✅ Metrics and monitoring
- ✅ Frontend accessibility
- ✅ Grafana dashboards
- ✅ Performance benchmarks

## 🔧 Test Commands Reference

### **Individual Component Tests**

```bash
# Test ML model only
docker run --rm -v $(pwd):/app -w /app python:3.11-slim bash -c "
    pip install torch numpy pandas &&
    python -c '
import sys
sys.path.append(\"backend\")
from backend.models.ssd_health_model import create_model
import numpy as np
model = create_model()
test_data = np.random.rand(100, 10).astype(np.float32)
result = model.predict_health(test_data)
print(f\"Prediction: {result[\"predicted_health\"]}\")
print(f\"Confidence: {result[\"confidence\"]:.3f}\")
'
"

# Test API code only
docker run --rm -v $(pwd):/app -w /app python:3.11-slim bash -c "
    pip install fastapi uvicorn pydantic &&
    python -c '
import sys
sys.path.append(\"backend\")
from backend.api.main import app
from backend.api.models import TelemetryRequest
print(\"API code validation successful!\")
'
"

# Test frontend only
docker run --rm -v $(pwd):/app -w /app node:18-alpine bash -c "
    cd frontend &&
    npm install --silent &&
    echo \"Frontend dependencies installed!\"
"
```

### **System Integration Tests**

```bash
# Test with running system
make up
sleep 60  # Wait for services to start
python3 test_drivedoctor.py
make down
```

### **Performance Testing**

```bash
# Run performance tests
docker run --rm -v $(pwd):/app -w /app python:3.11-slim bash -c "
    pip install -r requirements.txt &&
    python -m pytest tests/performance/ -v --benchmark-only
"
```

## 🎯 Expected Test Results

### **Level 1 Results (Component Testing)**
```
🧪 DriveDoctor Quick Test
========================================
Testing with Docker containers only...
No global dependencies will be installed!
========================================

🔍 Python Dependencies...
✅ Python Dependencies: SUCCESS
   Output: All imports successful!

🔍 ML Model Creation...
✅ ML Model Creation: SUCCESS
   Output: Model created successfully!
   Model parameters: 1234567

🔍 ML Model Prediction...
✅ ML Model Prediction: SUCCESS
   Output: Prediction: Healthy
   Confidence: 0.856

🔍 API Code Validation...
✅ API Code Validation: SUCCESS
   Output: API code validation successful!

🔍 Database Schema...
✅ Database Schema: SUCCESS
   Output: Database schema validation successful!

🔍 Frontend Dependencies...
✅ Frontend Dependencies: SUCCESS
   Output: Frontend dependencies installed!

========================================
📊 TEST SUMMARY
========================================
✅ PASS Python Dependencies
✅ PASS ML Model Creation
✅ PASS ML Model Prediction
✅ PASS API Code Validation
✅ PASS Database Schema
✅ PASS Frontend Dependencies

Overall: 6/6 tests passed

🎉 All core tests passed!
DriveDoctor components are working correctly.
```

### **Level 3 Results (Full System Testing)**
```
🧪 DriveDoctor System Test
==================================================
Test started at: 2024-01-15 10:30:00
API Base URL: http://localhost:8000
Frontend URL: http://localhost:3000
Grafana URL: http://localhost:3001
==================================================

🔍 Testing API Health...
✅ API Health: healthy
   Services: {'telemetry': True, 'prediction': True, 'monitoring': True}

🔍 Testing Telemetry Ingestion...
✅ Telemetry Ingestion: SUCCESS
   Drive ID: test_ssd_001
   Message: Telemetry data stored successfully

🔍 Testing Health Prediction...
✅ Health Prediction: SUCCESS
   Drive ID: test_ssd_002
   Predicted Health: Healthy
   Confidence: 0.856
   Probabilities: {'Healthy': 0.856, 'Degrading': 0.123, 'Failing': 0.021}

🔍 Testing Drive Status...
✅ Get All Drives: SUCCESS (1 drives)
✅ Get Drive Details: SUCCESS
   Drive: test_ssd_001
   Health Score: 85.2

🔍 Testing Metrics...
✅ Metrics: SUCCESS
   Total Drives: 1
   Healthy Drives: 1
   API Requests/sec: 10.5

🔍 Testing Alerts...
✅ Alerts: SUCCESS (0 alerts)

🔍 Testing Batch Report...
✅ Batch Report: SUCCESS
   Test ID: batch_1705312200
   Total Drives: 1
   Average Health: 85.2

🔍 Testing Frontend...
✅ Frontend: SUCCESS
   URL: http://localhost:3000

🔍 Testing Grafana...
✅ Grafana: SUCCESS
   URL: http://localhost:3001

🔍 Testing Performance...
✅ Performance Test: 10/10 successful
   Average Response Time: 0.045s
   Total Time: 0.450s

==================================================
📊 TEST SUMMARY
==================================================
✅ PASS API Health
✅ PASS Telemetry Ingestion
✅ PASS Health Prediction
✅ PASS Drive Status
✅ PASS Metrics
✅ PASS Alerts
✅ PASS Batch Report
✅ PASS Frontend
✅ PASS Grafana
✅ PASS Performance

Overall: 10/10 tests passed

🎉 All tests passed! DriveDoctor is working correctly.
```

## 🚨 Troubleshooting

### **Common Issues and Solutions**

#### **1. Docker Not Running**
```bash
# Error: Cannot connect to Docker daemon
# Solution: Start Docker Desktop
```

#### **2. Port Conflicts**
```bash
# Error: Port already in use
# Solution: Stop conflicting services or change ports
lsof -i :8000  # Check what's using port 8000
```

#### **3. Permission Issues**
```bash
# Error: Permission denied
# Solution: Make scripts executable
chmod +x test_commands.sh
chmod +x quick_test.py
chmod +x test_drivedoctor.py
```

#### **4. Network Issues**
```bash
# Error: Connection refused
# Solution: Check if services are running
docker-compose ps
```

### **Debug Commands**

```bash
# Check Docker status
docker --version
docker-compose --version

# Check running containers
docker ps

# Check logs
docker-compose logs

# Check specific service
docker-compose logs backend
docker-compose logs frontend
docker-compose logs postgres
```

## 📊 Test Coverage

### **What Gets Tested**

1. **ML Model**
   - Model creation and initialization
   - Prediction accuracy
   - Performance benchmarks
   - Error handling

2. **API Endpoints**
   - Health checks
   - Telemetry ingestion
   - Health prediction
   - Drive status
   - Metrics and alerts

3. **Database**
   - Schema validation
   - Connection testing
   - Data integrity
   - Performance queries

4. **Frontend**
   - Dependency installation
   - Build process
   - Accessibility
   - API integration

5. **Monitoring**
   - Grafana dashboards
   - Prometheus metrics
   - Alert system
   - Performance monitoring

6. **CI/CD**
   - Docker builds
   - Test automation
   - Deployment pipeline
   - Security scanning

## 🎯 Success Criteria

### **Minimum Requirements**
- ✅ All Level 1 tests pass
- ✅ Docker builds successful
- ✅ No global dependencies installed
- ✅ Services start without errors

### **Full Success**
- ✅ All Level 3 tests pass
- ✅ API response times < 100ms
- ✅ ML prediction accuracy > 90%
- ✅ Frontend loads successfully
- ✅ Grafana dashboards accessible
- ✅ Performance benchmarks met

## 🚀 Next Steps After Testing

Once all tests pass:

1. **Access the Platform**
   - Frontend: http://localhost:3000
   - API: http://localhost:8000
   - Grafana: http://localhost:3001
   - Jenkins: http://localhost:8080

2. **Explore Features**
   - View SSD health dashboards
   - Submit telemetry data
   - Test health predictions
   - Monitor system metrics

3. **Customize Configuration**
   - Modify alert thresholds
   - Adjust ML model parameters
   - Configure monitoring dashboards
   - Set up CI/CD pipelines

---

**All testing is done in Docker containers - nothing is installed globally on your system!** 🐳

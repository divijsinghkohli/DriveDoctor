#!/usr/bin/env python3
"""
DriveDoctor Testing Script
Tests the complete system functionality
"""

import requests
import json
import time
import random
import sys
from datetime import datetime

# Configuration
API_BASE_URL = "http://localhost:8000"
FRONTEND_URL = "http://localhost:3000"
GRAFANA_URL = "http://localhost:3001"

def test_api_health():
    """Test API health endpoint"""
    print("🔍 Testing API Health...")
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ API Health: {data['status']}")
            print(f"   Services: {data['services']}")
            return True
        else:
            print(f"❌ API Health Failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ API Health Error: {e}")
        return False

def test_telemetry_ingestion():
    """Test telemetry data ingestion"""
    print("\n🔍 Testing Telemetry Ingestion...")
    
    # Generate sample telemetry data
    telemetry_data = {
        "timestamp": time.time(),
        "drive_id": "test_ssd_001",
        "iops_read": random.uniform(800, 1200),
        "iops_write": random.uniform(600, 1000),
        "latency_read_us": random.uniform(50, 150),
        "latency_write_us": random.uniform(100, 300),
        "temperature_c": random.uniform(35, 60),
        "wear_leveling_pct": random.uniform(0, 50),
        "error_count": random.randint(0, 10),
        "power_consumption_w": random.uniform(3, 8),
        "bad_blocks": random.randint(0, 5),
        "reallocated_sectors": random.randint(0, 10),
        "health_score": random.uniform(20, 100),
        "predicted_failure_days": random.randint(1, 365) if random.random() < 0.3 else None
    }
    
    try:
        response = requests.post(f"{API_BASE_URL}/api/telemetry", 
                               json=telemetry_data, timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Telemetry Ingestion: SUCCESS")
            print(f"   Drive ID: {data['drive_id']}")
            print(f"   Message: {data['message']}")
            return True
        else:
            print(f"❌ Telemetry Ingestion Failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Telemetry Ingestion Error: {e}")
        return False

def test_health_prediction():
    """Test health prediction endpoint"""
    print("\n🔍 Testing Health Prediction...")
    
    # Sample telemetry for prediction
    telemetry_data = {
        "timestamp": time.time(),
        "drive_id": "test_ssd_002",
        "iops_read": 1000.0,
        "iops_write": 800.0,
        "latency_read_us": 75.0,
        "latency_write_us": 150.0,
        "temperature_c": 45.0,
        "wear_leveling_pct": 15.0,
        "error_count": 3,
        "power_consumption_w": 5.5,
        "bad_blocks": 0,
        "reallocated_sectors": 0,
        "health_score": 85.0
    }
    
    prediction_request = {
        "drive_id": "test_ssd_002",
        "telemetry_data": telemetry_data
    }
    
    try:
        response = requests.post(f"{API_BASE_URL}/api/predict", 
                               json=prediction_request, timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health Prediction: SUCCESS")
            print(f"   Drive ID: {data['drive_id']}")
            print(f"   Predicted Health: {data['predicted_health']}")
            print(f"   Confidence: {data['confidence']:.3f}")
            print(f"   Probabilities: {data['probabilities']}")
            return True
        else:
            print(f"❌ Health Prediction Failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Health Prediction Error: {e}")
        return False

def test_drive_status():
    """Test drive status endpoints"""
    print("\n🔍 Testing Drive Status...")
    
    try:
        # Test get all drives
        response = requests.get(f"{API_BASE_URL}/api/drives", timeout=10)
        if response.status_code == 200:
            drives = response.json()
            print(f"✅ Get All Drives: SUCCESS ({len(drives)} drives)")
            
            # Test specific drive
            if drives:
                drive_id = drives[0]['drive_id']
                response = requests.get(f"{API_BASE_URL}/api/drives/{drive_id}", timeout=10)
                if response.status_code == 200:
                    drive_data = response.json()
                    print(f"✅ Get Drive Details: SUCCESS")
                    print(f"   Drive: {drive_data['drive_id']}")
                    print(f"   Health Score: {drive_data.get('health_score', 'N/A')}")
                    return True
                else:
                    print(f"❌ Get Drive Details Failed: {response.status_code}")
                    return False
            else:
                print("⚠️  No drives found - this is expected for fresh system")
                return True
        else:
            print(f"❌ Get All Drives Failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Drive Status Error: {e}")
        return False

def test_metrics():
    """Test metrics endpoint"""
    print("\n🔍 Testing Metrics...")
    
    try:
        response = requests.get(f"{API_BASE_URL}/api/metrics", timeout=10)
        if response.status_code == 200:
            metrics = response.json()
            print(f"✅ Metrics: SUCCESS")
            print(f"   Total Drives: {metrics.get('total_drives', 'N/A')}")
            print(f"   Healthy Drives: {metrics.get('healthy_drives', 'N/A')}")
            print(f"   API Requests/sec: {metrics.get('api_requests_per_second', 'N/A')}")
            return True
        else:
            print(f"❌ Metrics Failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Metrics Error: {e}")
        return False

def test_alerts():
    """Test alerts endpoint"""
    print("\n🔍 Testing Alerts...")
    
    try:
        response = requests.get(f"{API_BASE_URL}/api/alerts", timeout=10)
        if response.status_code == 200:
            alerts_data = response.json()
            alerts = alerts_data.get('alerts', [])
            print(f"✅ Alerts: SUCCESS ({len(alerts)} alerts)")
            return True
        else:
            print(f"❌ Alerts Failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Alerts Error: {e}")
        return False

def test_batch_report():
    """Test batch report endpoint"""
    print("\n🔍 Testing Batch Report...")
    
    try:
        response = requests.get(f"{API_BASE_URL}/api/reports/batch", timeout=10)
        if response.status_code == 200:
            report = response.json()
            print(f"✅ Batch Report: SUCCESS")
            print(f"   Test ID: {report.get('test_id', 'N/A')}")
            print(f"   Total Drives: {report.get('total_drives', 'N/A')}")
            print(f"   Average Health: {report.get('average_health_score', 'N/A')}")
            return True
        else:
            print(f"❌ Batch Report Failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Batch Report Error: {e}")
        return False

def test_frontend():
    """Test frontend accessibility"""
    print("\n🔍 Testing Frontend...")
    
    try:
        response = requests.get(FRONTEND_URL, timeout=10)
        if response.status_code == 200:
            print(f"✅ Frontend: SUCCESS")
            print(f"   URL: {FRONTEND_URL}")
            return True
        else:
            print(f"❌ Frontend Failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Frontend Error: {e}")
        return False

def test_grafana():
    """Test Grafana accessibility"""
    print("\n🔍 Testing Grafana...")
    
    try:
        response = requests.get(GRAFANA_URL, timeout=10)
        if response.status_code == 200:
            print(f"✅ Grafana: SUCCESS")
            print(f"   URL: {GRAFANA_URL}")
            return True
        else:
            print(f"❌ Grafana Failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Grafana Error: {e}")
        return False

def run_performance_test():
    """Run basic performance test"""
    print("\n🔍 Testing Performance...")
    
    start_time = time.time()
    success_count = 0
    total_requests = 10
    
    for i in range(total_requests):
        try:
            response = requests.get(f"{API_BASE_URL}/health", timeout=5)
            if response.status_code == 200:
                success_count += 1
        except:
            pass
    
    end_time = time.time()
    total_time = end_time - start_time
    avg_time = total_time / total_requests
    
    print(f"✅ Performance Test: {success_count}/{total_requests} successful")
    print(f"   Average Response Time: {avg_time:.3f}s")
    print(f"   Total Time: {total_time:.3f}s")
    
    return success_count == total_requests

def main():
    """Run all tests"""
    print("🧪 DriveDoctor System Test")
    print("=" * 50)
    print(f"Test started at: {datetime.now()}")
    print(f"API Base URL: {API_BASE_URL}")
    print(f"Frontend URL: {FRONTEND_URL}")
    print(f"Grafana URL: {GRAFANA_URL}")
    print("=" * 50)
    
    tests = [
        ("API Health", test_api_health),
        ("Telemetry Ingestion", test_telemetry_ingestion),
        ("Health Prediction", test_health_prediction),
        ("Drive Status", test_drive_status),
        ("Metrics", test_metrics),
        ("Alerts", test_alerts),
        ("Batch Report", test_batch_report),
        ("Frontend", test_frontend),
        ("Grafana", test_grafana),
        ("Performance", run_performance_test),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} Exception: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 TEST SUMMARY")
    print("=" * 50)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! DriveDoctor is working correctly.")
    else:
        print("⚠️  Some tests failed. Check the logs above for details.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

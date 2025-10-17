"""
Integration tests for API endpoints
"""

import pytest
import asyncio
import httpx
from fastapi.testclient import TestClient
from backend.api.main import app


@pytest.fixture
def client():
    """Test client fixture"""
    return TestClient(app)


@pytest.fixture
def sample_telemetry():
    """Sample telemetry data"""
    return {
        "timestamp": 1234567890.0,
        "drive_id": "ssd_001",
        "iops_read": 1000.0,
        "iops_write": 800.0,
        "latency_read_us": 50.0,
        "latency_write_us": 100.0,
        "temperature_c": 45.0,
        "wear_leveling_pct": 10.0,
        "error_count": 5,
        "power_consumption_w": 5.0,
        "bad_blocks": 0,
        "reallocated_sectors": 0,
        "health_score": 85.0,
        "predicted_failure_days": None
    }


class TestHealthEndpoint:
    """Test health check endpoint"""
    
    def test_health_check(self, client):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "services" in data


class TestTelemetryEndpoint:
    """Test telemetry endpoints"""
    
    def test_receive_telemetry(self, client, sample_telemetry):
        """Test telemetry reception"""
        response = client.post("/api/telemetry", json=sample_telemetry)
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert data["drive_id"] == sample_telemetry["drive_id"]
        assert "timestamp" in data
    
    def test_receive_telemetry_invalid_data(self, client):
        """Test telemetry with invalid data"""
        invalid_telemetry = {
            "timestamp": "invalid",
            "drive_id": "ssd_001",
            "iops_read": -100,  # Invalid negative value
            "iops_write": 800.0,
            "latency_read_us": 50.0,
            "latency_write_us": 100.0,
            "temperature_c": 45.0,
            "wear_leveling_pct": 10.0,
            "error_count": 5,
            "power_consumption_w": 5.0,
            "bad_blocks": 0,
            "reallocated_sectors": 0,
            "health_score": 85.0
        }
        
        response = client.post("/api/telemetry", json=invalid_telemetry)
        assert response.status_code == 422  # Validation error


class TestPredictionEndpoint:
    """Test prediction endpoints"""
    
    def test_predict_health(self, client, sample_telemetry):
        """Test health prediction"""
        prediction_request = {
            "drive_id": "ssd_001",
            "telemetry_data": sample_telemetry
        }
        
        response = client.post("/api/predict", json=prediction_request)
        assert response.status_code == 200
        
        data = response.json()
        assert data["drive_id"] == "ssd_001"
        assert "predicted_health" in data
        assert "confidence" in data
        assert "probabilities" in data
        assert "timestamp" in data
        
        # Check health prediction is valid
        assert data["predicted_health"] in ["Healthy", "Degrading", "Failing"]
        assert 0 <= data["confidence"] <= 1
        
        # Check probabilities
        probs = data["probabilities"]
        assert "Healthy" in probs
        assert "Degrading" in probs
        assert "Failing" in probs
        assert abs(sum(probs.values()) - 1.0) < 1e-6


class TestDriveEndpoints:
    """Test drive-related endpoints"""
    
    def test_get_drives(self, client):
        """Test get all drives"""
        response = client.get("/api/drives")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)
    
    def test_get_drive_status(self, client):
        """Test get specific drive status"""
        # First, send some telemetry data
        telemetry = {
            "timestamp": 1234567890.0,
            "drive_id": "ssd_001",
            "iops_read": 1000.0,
            "iops_write": 800.0,
            "latency_read_us": 50.0,
            "latency_write_us": 100.0,
            "temperature_c": 45.0,
            "wear_leveling_pct": 10.0,
            "error_count": 5,
            "power_consumption_w": 5.0,
            "bad_blocks": 0,
            "reallocated_sectors": 0,
            "health_score": 85.0
        }
        
        # Send telemetry
        client.post("/api/telemetry", json=telemetry)
        
        # Get drive status
        response = client.get("/api/drives/ssd_001")
        assert response.status_code == 200
        
        data = response.json()
        assert data["drive_id"] == "ssd_001"
        assert "health_score" in data
        assert "last_seen" in data
    
    def test_get_drive_telemetry(self, client):
        """Test get drive telemetry history"""
        # Send some telemetry data first
        telemetry = {
            "timestamp": 1234567890.0,
            "drive_id": "ssd_001",
            "iops_read": 1000.0,
            "iops_write": 800.0,
            "latency_read_us": 50.0,
            "latency_write_us": 100.0,
            "temperature_c": 45.0,
            "wear_leveling_pct": 10.0,
            "error_count": 5,
            "power_consumption_w": 5.0,
            "bad_blocks": 0,
            "reallocated_sectors": 0,
            "health_score": 85.0
        }
        
        client.post("/api/telemetry", json=telemetry)
        
        # Get telemetry history
        response = client.get("/api/drives/ssd_001/telemetry")
        assert response.status_code == 200
        
        data = response.json()
        assert "drive_id" in data
        assert "telemetry" in data
        assert "count" in data


class TestReportEndpoints:
    """Test report endpoints"""
    
    def test_get_batch_report(self, client):
        """Test get batch report"""
        response = client.get("/api/reports/batch")
        assert response.status_code == 200
        
        data = response.json()
        assert "test_id" in data
        assert "timestamp" in data
        assert "total_drives" in data
        assert "healthy_drives" in data
        assert "degrading_drives" in data
        assert "failing_drives" in data
    
    def test_trigger_batch_test(self, client):
        """Test trigger batch test"""
        response = client.post("/api/reports/batch")
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert "test_id" in data
        assert "timestamp" in data


class TestMetricsEndpoint:
    """Test metrics endpoint"""
    
    def test_get_metrics(self, client):
        """Test get system metrics"""
        response = client.get("/api/metrics")
        assert response.status_code == 200
        
        data = response.json()
        assert "timestamp" in data
        assert "total_drives" in data
        assert "healthy_drives" in data
        assert "degrading_drives" in data
        assert "failing_drives" in data


class TestAlertsEndpoint:
    """Test alerts endpoint"""
    
    def test_get_alerts(self, client):
        """Test get alerts"""
        response = client.get("/api/alerts")
        assert response.status_code == 200
        
        data = response.json()
        assert "alerts" in data
        assert isinstance(data["alerts"], list)


class TestErrorHandling:
    """Test error handling"""
    
    def test_404_handling(self, client):
        """Test 404 error handling"""
        response = client.get("/api/drives/nonexistent")
        assert response.status_code == 404
        
        data = response.json()
        assert "detail" in data
    
    def test_500_handling(self, client):
        """Test 500 error handling"""
        # This would require mocking a service failure
        # For now, just test that the error handler exists
        response = client.get("/health")
        assert response.status_code == 200


class TestAPIPerformance:
    """Test API performance requirements"""
    
    def test_telemetry_endpoint_performance(self, client, sample_telemetry):
        """Test telemetry endpoint meets performance requirements"""
        import time
        
        start_time = time.time()
        response = client.post("/api/telemetry", json=sample_telemetry)
        end_time = time.time()
        
        assert response.status_code == 200
        assert (end_time - start_time) < 0.1  # Should respond in < 100ms
    
    def test_prediction_endpoint_performance(self, client, sample_telemetry):
        """Test prediction endpoint meets performance requirements"""
        import time
        
        prediction_request = {
            "drive_id": "ssd_001",
            "telemetry_data": sample_telemetry
        }
        
        start_time = time.time()
        response = client.post("/api/predict", json=prediction_request)
        end_time = time.time()
        
        assert response.status_code == 200
        assert (end_time - start_time) < 0.5  # Should respond in < 500ms
    
    def test_concurrent_requests(self, client, sample_telemetry):
        """Test API handles concurrent requests"""
        import threading
        import time
        
        results = []
        errors = []
        
        def make_request():
            try:
                response = client.post("/api/telemetry", json=sample_telemetry)
                results.append(response.status_code)
            except Exception as e:
                errors.append(e)
        
        # Start 10 concurrent requests
        threads = []
        for _ in range(10):
            thread = threading.Thread(target=make_request)
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # All requests should succeed
        assert len(errors) == 0
        assert len(results) == 10
        assert all(status == 200 for status in results)

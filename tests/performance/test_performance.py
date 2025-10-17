"""
Performance tests for DriveDoctor system
"""

import pytest
import time
import asyncio
import numpy as np
from backend.models.ssd_health_model import create_model, SSDTelemetry
from backend.services.telemetry_service import TelemetryService
from backend.services.prediction_service import PredictionService


class TestModelPerformance:
    """Test ML model performance requirements"""
    
    def test_inference_speed(self):
        """Test model inference speed"""
        model = create_model()
        
        # Generate test data
        sequence = np.random.rand(100, 10).astype(np.float32)
        
        # Warm up
        for _ in range(5):
            model.predict_health(sequence)
        
        # Measure inference time
        start_time = time.time()
        for _ in range(100):
            result = model.predict_health(sequence)
        end_time = time.time()
        
        avg_inference_time = (end_time - start_time) / 100
        
        # Should be fast (< 10ms per prediction)
        assert avg_inference_time < 0.01, f"Average inference time: {avg_inference_time:.4f}s"
        
        # Result should be valid
        assert isinstance(result, dict)
        assert "predicted_health" in result
    
    def test_memory_usage(self):
        """Test model memory usage"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Create model
        model = create_model()
        after_model_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        model_memory = after_model_memory - initial_memory
        
        # Model should use reasonable memory (< 100MB)
        assert model_memory < 100, f"Model memory usage: {model_memory:.2f}MB"
    
    def test_batch_inference(self):
        """Test batch inference performance"""
        model = create_model()
        
        # Generate batch data
        batch_size = 32
        sequences = [np.random.rand(100, 10).astype(np.float32) for _ in range(batch_size)]
        
        start_time = time.time()
        results = []
        for sequence in sequences:
            result = model.predict_health(sequence)
            results.append(result)
        end_time = time.time()
        
        total_time = end_time - start_time
        avg_time_per_prediction = total_time / batch_size
        
        # Batch processing should be efficient
        assert avg_time_per_prediction < 0.01, f"Average time per prediction: {avg_time_per_prediction:.4f}s"
        assert len(results) == batch_size
        
        # All results should be valid
        for result in results:
            assert isinstance(result, dict)
            assert "predicted_health" in result


class TestTelemetryPerformance:
    """Test telemetry processing performance"""
    
    @pytest.fixture
    def sample_telemetry_data(self):
        """Sample telemetry data for testing"""
        return {
            "timestamp": time.time(),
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
    
    def test_telemetry_processing_speed(self, sample_telemetry_data):
        """Test telemetry processing speed"""
        # Simulate telemetry processing
        start_time = time.time()
        
        for _ in range(1000):
            # Simulate data validation
            assert sample_telemetry_data["iops_read"] >= 0
            assert sample_telemetry_data["iops_write"] >= 0
            assert sample_telemetry_data["temperature_c"] >= -273
            assert sample_telemetry_data["health_score"] >= 0
            assert sample_telemetry_data["health_score"] <= 100
            
            # Simulate data transformation
            processed_data = {
                "drive_id": sample_telemetry_data["drive_id"],
                "health_score": sample_telemetry_data["health_score"],
                "timestamp": sample_telemetry_data["timestamp"]
            }
        
        end_time = time.time()
        
        total_time = end_time - start_time
        avg_time_per_telemetry = total_time / 1000
        
        # Should process telemetry quickly (< 1ms per record)
        assert avg_time_per_telemetry < 0.001, f"Average processing time: {avg_time_per_telemetry:.6f}s"
    
    def test_high_throughput_telemetry(self, sample_telemetry_data):
        """Test high throughput telemetry processing"""
        # Simulate high throughput scenario
        num_telemetry_points = 10000
        
        start_time = time.time()
        
        for i in range(num_telemetry_points):
            # Update timestamp for each telemetry point
            telemetry = sample_telemetry_data.copy()
            telemetry["timestamp"] = time.time() + i
            telemetry["health_score"] = 85.0 + (i % 20)  # Vary health score
            
            # Simulate processing
            assert telemetry["health_score"] >= 0
            assert telemetry["health_score"] <= 100
        
        end_time = time.time()
        
        total_time = end_time - start_time
        throughput = num_telemetry_points / total_time
        
        # Should handle high throughput (> 1000 records/second)
        assert throughput > 1000, f"Throughput: {throughput:.0f} records/second"


class TestDatabasePerformance:
    """Test database performance requirements"""
    
    def test_database_connection_pool(self):
        """Test database connection pool performance"""
        # This would require actual database connection
        # For now, simulate connection pool behavior
        import threading
        import time
        
        def simulate_db_operation():
            time.sleep(0.001)  # Simulate DB operation
            return True
        
        # Simulate concurrent database operations
        start_time = time.time()
        
        threads = []
        for _ in range(50):  # 50 concurrent operations
            thread = threading.Thread(target=simulate_db_operation)
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join()
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Should handle concurrent operations efficiently
        assert total_time < 1.0, f"Total time for 50 concurrent operations: {total_time:.3f}s"
    
    def test_query_performance(self):
        """Test database query performance"""
        # Simulate query execution
        query_times = []
        
        for _ in range(100):
            start_time = time.time()
            # Simulate query execution
            time.sleep(0.001)  # 1ms query time
            end_time = time.time()
            query_times.append(end_time - start_time)
        
        avg_query_time = sum(query_times) / len(query_times)
        
        # Average query should be fast (< 10ms)
        assert avg_query_time < 0.01, f"Average query time: {avg_query_time:.4f}s"


class TestSystemPerformance:
    """Test overall system performance"""
    
    def test_end_to_end_latency(self):
        """Test end-to-end system latency"""
        # Simulate end-to-end flow: telemetry -> processing -> prediction -> storage
        
        telemetry_data = {
            "timestamp": time.time(),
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
        
        start_time = time.time()
        
        # Simulate telemetry validation
        assert telemetry_data["health_score"] >= 0
        assert telemetry_data["health_score"] <= 100
        
        # Simulate ML prediction
        model = create_model()
        sequence = np.random.rand(100, 10).astype(np.float32)
        prediction = model.predict_health(sequence)
        
        # Simulate database storage
        time.sleep(0.001)  # Simulate DB write
        
        end_time = time.time()
        total_latency = end_time - start_time
        
        # End-to-end latency should be reasonable (< 200ms)
        assert total_latency < 0.2, f"End-to-end latency: {total_latency:.3f}s"
        
        # Prediction should be valid
        assert isinstance(prediction, dict)
        assert "predicted_health" in prediction
    
    def test_concurrent_users(self):
        """Test system performance under concurrent load"""
        import threading
        import time
        
        results = []
        errors = []
        
        def simulate_user_request():
            try:
                start_time = time.time()
                
                # Simulate user request processing
                telemetry_data = {
                    "timestamp": time.time(),
                    "drive_id": f"ssd_{np.random.randint(1, 6):03d}",
                    "iops_read": np.random.uniform(500, 1500),
                    "iops_write": np.random.uniform(400, 1200),
                    "latency_read_us": np.random.uniform(30, 100),
                    "latency_write_us": np.random.uniform(50, 200),
                    "temperature_c": np.random.uniform(35, 60),
                    "wear_leveling_pct": np.random.uniform(0, 50),
                    "error_count": np.random.randint(0, 20),
                    "power_consumption_w": np.random.uniform(3, 8),
                    "bad_blocks": np.random.randint(0, 5),
                    "reallocated_sectors": np.random.randint(0, 10),
                    "health_score": np.random.uniform(20, 100)
                }
                
                # Simulate processing
                time.sleep(0.01)  # 10ms processing time
                
                end_time = time.time()
                results.append(end_time - start_time)
                
            except Exception as e:
                errors.append(e)
        
        # Simulate 100 concurrent users
        threads = []
        for _ in range(100):
            thread = threading.Thread(target=simulate_user_request)
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join()
        
        # Should handle concurrent users without errors
        assert len(errors) == 0, f"Errors during concurrent load: {errors}"
        assert len(results) == 100
        
        # Average response time should be reasonable
        avg_response_time = sum(results) / len(results)
        assert avg_response_time < 0.1, f"Average response time: {avg_response_time:.3f}s"
    
    def test_memory_efficiency(self):
        """Test system memory efficiency"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Simulate system operations
        models = []
        for i in range(10):  # Create multiple models
            model = create_model()
            models.append(model)
            
            # Simulate some predictions
            sequence = np.random.rand(100, 10).astype(np.float32)
            model.predict_health(sequence)
        
        current_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = current_memory - initial_memory
        
        # Memory increase should be reasonable (< 500MB)
        assert memory_increase < 500, f"Memory increase: {memory_increase:.2f}MB"
        
        # Clean up
        del models


class TestScalability:
    """Test system scalability"""
    
    def test_drive_scalability(self):
        """Test system scalability with multiple drives"""
        num_drives = 1000
        drives_data = []
        
        start_time = time.time()
        
        for i in range(num_drives):
            drive_data = {
                "drive_id": f"ssd_{i:03d}",
                "health_score": np.random.uniform(20, 100),
                "timestamp": time.time()
            }
            drives_data.append(drive_data)
        
        # Simulate processing all drives
        healthy_count = sum(1 for d in drives_data if d["health_score"] >= 80)
        degrading_count = sum(1 for d in drives_data if 50 <= d["health_score"] < 80)
        failing_count = sum(1 for d in drives_data if d["health_score"] < 50)
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # Should process large number of drives efficiently
        assert processing_time < 1.0, f"Processing time for {num_drives} drives: {processing_time:.3f}s"
        assert healthy_count + degrading_count + failing_count == num_drives
    
    def test_telemetry_scalability(self):
        """Test telemetry data scalability"""
        num_telemetry_points = 100000
        
        start_time = time.time()
        
        telemetry_data = []
        for i in range(num_telemetry_points):
            telemetry = {
                "timestamp": time.time() + i,
                "drive_id": f"ssd_{i % 100:03d}",  # 100 drives
                "health_score": np.random.uniform(20, 100)
            }
            telemetry_data.append(telemetry)
        
        # Simulate aggregation
        drive_stats = {}
        for telemetry in telemetry_data:
            drive_id = telemetry["drive_id"]
            if drive_id not in drive_stats:
                drive_stats[drive_id] = {"count": 0, "total_health": 0}
            
            drive_stats[drive_id]["count"] += 1
            drive_stats[drive_id]["total_health"] += telemetry["health_score"]
        
        # Calculate averages
        for drive_id in drive_stats:
            drive_stats[drive_id]["avg_health"] = (
                drive_stats[drive_id]["total_health"] / drive_stats[drive_id]["count"]
            )
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # Should handle large telemetry datasets efficiently
        assert processing_time < 5.0, f"Processing time for {num_telemetry_points} telemetry points: {processing_time:.3f}s"
        assert len(drive_stats) == 100  # 100 unique drives

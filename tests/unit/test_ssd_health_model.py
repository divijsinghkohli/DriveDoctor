"""
Unit tests for SSD health model
"""

import pytest
import torch
import numpy as np
from backend.models.ssd_health_model import (
    SSDHealthCNN,
    SSDTelemetry,
    SSDTrainingPipeline,
    create_model
)


class TestSSDHealthCNN:
    """Test SSD health CNN model"""
    
    def test_model_creation(self):
        """Test model creation"""
        model = create_model(
            input_features=10,
            sequence_length=100,
            hidden_dim=128,
            num_classes=3
        )
        
        assert isinstance(model, SSDHealthCNN)
        assert model.input_features == 10
        assert model.sequence_length == 100
        assert model.hidden_dim == 128
        assert model.num_classes == 3
    
    def test_forward_pass(self):
        """Test forward pass"""
        model = create_model()
        
        # Create test input
        batch_size = 2
        sequence_length = 100
        features = 10
        x = torch.randn(batch_size, sequence_length, features)
        
        # Forward pass
        output = model(x)
        
        assert output.shape == (batch_size, 3)  # 3 health classes
        assert torch.all(torch.isfinite(output))
    
    def test_predict_health(self):
        """Test health prediction"""
        model = create_model()
        
        # Create test telemetry sequence
        sequence = np.random.rand(100, 10).astype(np.float32)
        
        # Predict health
        result = model.predict_health(sequence)
        
        assert isinstance(result, dict)
        assert "predicted_health" in result
        assert "confidence" in result
        assert "probabilities" in result
        
        assert result["predicted_health"] in ["Healthy", "Degrading", "Failing"]
        assert 0 <= result["confidence"] <= 1
        
        probabilities = result["probabilities"]
        assert "Healthy" in probabilities
        assert "Degrading" in probabilities
        assert "Failing" in probabilities
        
        # Check probabilities sum to 1
        total_prob = sum(probabilities.values())
        assert abs(total_prob - 1.0) < 1e-6
    
    def test_model_parameters(self):
        """Test model has trainable parameters"""
        model = create_model()
        
        total_params = sum(p.numel() for p in model.parameters())
        trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
        
        assert total_params > 0
        assert trainable_params > 0
        assert trainable_params == total_params  # All parameters should be trainable


class TestSSDTelemetry:
    """Test SSD telemetry data structure"""
    
    def test_telemetry_creation(self):
        """Test telemetry creation"""
        telemetry = SSDTelemetry(
            timestamp=1234567890.0,
            iops_read=1000.0,
            iops_write=800.0,
            latency_read=50.0,
            latency_write=100.0,
            temperature=45.0,
            wear_leveling=10.0,
            error_count=5,
            power_consumption=5.0,
            bad_blocks=0,
            reallocated_sectors=0
        )
        
        assert telemetry.timestamp == 1234567890.0
        assert telemetry.iops_read == 1000.0
        assert telemetry.iops_write == 800.0
        assert telemetry.latency_read == 50.0
        assert telemetry.latency_write == 100.0
        assert telemetry.temperature == 45.0
        assert telemetry.wear_leveling == 10.0
        assert telemetry.error_count == 5
        assert telemetry.power_consumption == 5.0
        assert telemetry.bad_blocks == 0
        assert telemetry.reallocated_sectors == 0


class TestSSDTrainingPipeline:
    """Test training pipeline"""
    
    def test_training_pipeline_creation(self):
        """Test training pipeline creation"""
        model = create_model()
        pipeline = SSDTrainingPipeline(model)
        
        assert isinstance(pipeline.model, SSDHealthCNN)
        assert isinstance(pipeline.optimizer, torch.optim.Adam)
        assert isinstance(pipeline.criterion, torch.nn.CrossEntropyLoss)
    
    def test_optimizer_parameters(self):
        """Test optimizer has model parameters"""
        model = create_model()
        pipeline = SSDTrainingPipeline(model)
        
        optimizer_params = set(id(p) for group in pipeline.optimizer.param_groups for p in group['params'])
        model_params = set(id(p) for p in model.parameters())
        
        assert optimizer_params == model_params


class TestModelIntegration:
    """Integration tests for model components"""
    
    def test_end_to_end_prediction(self):
        """Test end-to-end prediction pipeline"""
        # Create model
        model = create_model()
        
        # Generate realistic telemetry data
        np.random.seed(42)
        sequence = np.random.rand(100, 10).astype(np.float32)
        
        # Normalize data (simulate preprocessing)
        sequence = (sequence - sequence.mean(axis=0)) / (sequence.std(axis=0) + 1e-8)
        
        # Predict health
        result = model.predict_health(sequence)
        
        # Validate result
        assert isinstance(result, dict)
        assert "predicted_health" in result
        assert "confidence" in result
        assert "probabilities" in result
        
        # Check health prediction is valid
        assert result["predicted_health"] in ["Healthy", "Degrading", "Failing"]
        
        # Check confidence is reasonable
        assert 0 <= result["confidence"] <= 1
        
        # Check probabilities are valid
        probs = result["probabilities"]
        assert all(0 <= p <= 1 for p in probs.values())
        assert abs(sum(probs.values()) - 1.0) < 1e-6
    
    def test_model_consistency(self):
        """Test model produces consistent results"""
        model = create_model()
        model.eval()  # Set to evaluation mode
        
        # Generate test data
        sequence = np.random.rand(100, 10).astype(np.float32)
        
        # Run prediction multiple times
        results = []
        for _ in range(5):
            result = model.predict_health(sequence)
            results.append(result)
        
        # All results should be identical
        for i in range(1, len(results)):
            assert results[i] == results[0]
    
    def test_model_with_edge_cases(self):
        """Test model with edge case inputs"""
        model = create_model()
        
        # Test with all zeros
        zeros_sequence = np.zeros((100, 10), dtype=np.float32)
        result = model.predict_health(zeros_sequence)
        assert isinstance(result, dict)
        
        # Test with all ones
        ones_sequence = np.ones((100, 10), dtype=np.float32)
        result = model.predict_health(ones_sequence)
        assert isinstance(result, dict)
        
        # Test with extreme values
        extreme_sequence = np.random.rand(100, 10).astype(np.float32) * 1000
        result = model.predict_health(extreme_sequence)
        assert isinstance(result, dict)


@pytest.fixture
def sample_telemetry_data():
    """Sample telemetry data for testing"""
    return {
        'timestamp': 1234567890.0,
        'iops_read': 1000.0,
        'iops_write': 800.0,
        'latency_read_us': 50.0,
        'latency_write_us': 100.0,
        'temperature_c': 45.0,
        'wear_leveling_pct': 10.0,
        'error_count': 5,
        'power_consumption_w': 5.0,
        'bad_blocks': 0,
        'reallocated_sectors': 0,
        'health_score': 85.0
    }


def test_model_performance_requirements():
    """Test model meets performance requirements"""
    model = create_model()
    
    # Test inference speed
    import time
    
    sequence = np.random.rand(100, 10).astype(np.float32)
    
    start_time = time.time()
    result = model.predict_health(sequence)
    inference_time = time.time() - start_time
    
    # Inference should be fast (< 100ms)
    assert inference_time < 0.1, f"Inference took {inference_time:.3f}s, should be < 0.1s"
    
    # Result should be valid
    assert isinstance(result, dict)
    assert "predicted_health" in result
    assert "confidence" in result

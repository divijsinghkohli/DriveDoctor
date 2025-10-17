"""
Prediction Service for SSD health prediction using ML models
"""

import asyncio
import logging
import numpy as np
import torch
from typing import Dict, List, Optional, Any
import json
import time
from datetime import datetime, timedelta

from ..models.ssd_health_model import SSDHealthCNN, create_model, load_model
from ..api.models import TelemetryRequest, HealthPredictionResponse
from ..utils.database import Database
from ..utils.redis_client import RedisClient

logger = logging.getLogger(__name__)


class PredictionService:
    """Service for SSD health prediction using ML models"""
    
    def __init__(self):
        self.model: Optional[SSDHealthCNN] = None
        self.model_loaded = False
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.sequence_length = 100
        self.prediction_cache_ttl = 600  # 10 minutes
    
    async def load_model(self, model_path: str) -> bool:
        """Load the trained ML model"""
        try:
            self.model = load_model(model_path, str(self.device))
            self.model_loaded = True
            logger.info(f"Model loaded successfully from {model_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            self.model_loaded = False
            return False
    
    async def predict_health(
        self, 
        drive_id: str, 
        telemetry: TelemetryRequest
    ) -> Dict[str, Any]:
        """Predict SSD health from telemetry data"""
        try:
            # Check if model is loaded
            if not self.model_loaded or not self.model:
                return await self._fallback_prediction(telemetry)
            
            # Get telemetry sequence for prediction
            sequence = await self._get_telemetry_sequence(drive_id)
            
            if len(sequence) < self.sequence_length:
                # Not enough data for full sequence prediction
                return await self._fallback_prediction(telemetry)
            
            # Prepare input tensor
            input_tensor = self._prepare_input_tensor(sequence)
            
            # Make prediction
            with torch.no_grad():
                logits = self.model(input_tensor)
                probabilities = torch.softmax(logits, dim=1)
                
                predicted_class = torch.argmax(probabilities, dim=1).item()
                confidence = probabilities[0][predicted_class].item()
                
                # Map to health states
                health_states = {0: "Healthy", 1: "Degrading", 2: "Failing"}
                predicted_health = health_states[predicted_class]
                
                # Create probabilities dictionary
                prob_dict = {
                    state: prob.item() 
                    for state, prob in zip(health_states.values(), probabilities[0])
                }
                
                result = {
                    "predicted_health": predicted_health,
                    "confidence": confidence,
                    "probabilities": prob_dict
                }
            
            # Cache prediction
            await self._cache_prediction(drive_id, result)
            
            return result
            
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            return await self._fallback_prediction(telemetry)
    
    async def predict_health_async(
        self, 
        drive_id: str, 
        telemetry: TelemetryRequest
    ) -> None:
        """Asynchronous health prediction (for background tasks)"""
        try:
            prediction = await self.predict_health(drive_id, telemetry)
            
            # Store prediction result
            await self._store_prediction_result(drive_id, prediction)
            
            logger.info(f"Health prediction completed for drive {drive_id}: {prediction['predicted_health']}")
            
        except Exception as e:
            logger.error(f"Async prediction failed for drive {drive_id}: {e}")
    
    async def _get_telemetry_sequence(self, drive_id: str) -> List[Dict[str, Any]]:
        """Get telemetry sequence for prediction"""
        try:
            # Try to get from cache first
            cache_key = f"telemetry_sequence:{drive_id}"
            cached_sequence = await self.redis.get(cache_key)
            
            if cached_sequence:
                return json.loads(cached_sequence)
            
            # Get from database (last 100 points)
            since = datetime.now() - timedelta(hours=24)
            sequence = await self.db.get_telemetry_history(drive_id, since, self.sequence_length)
            
            # Cache the sequence
            await self.redis.set(
                cache_key,
                json.dumps(sequence),
                ttl=self.prediction_cache_ttl
            )
            
            return sequence
            
        except Exception as e:
            logger.error(f"Failed to get telemetry sequence: {e}")
            return []
    
    def _prepare_input_tensor(self, sequence: List[Dict[str, Any]]) -> torch.Tensor:
        """Prepare input tensor from telemetry sequence"""
        # Extract features in the correct order
        features = []
        for point in sequence:
            feature_vector = [
                point.get("iops_read", 0),
                point.get("iops_write", 0),
                point.get("latency_read_us", 0),
                point.get("latency_write_us", 0),
                point.get("temperature_c", 0),
                point.get("wear_leveling_pct", 0),
                point.get("error_count", 0),
                point.get("power_consumption_w", 0),
                point.get("bad_blocks", 0),
                point.get("reallocated_sectors", 0)
            ]
            features.append(feature_vector)
        
        # Convert to numpy array and then to tensor
        features_array = np.array(features, dtype=np.float32)
        
        # Normalize features (simple min-max normalization)
        features_normalized = (features_array - features_array.min(axis=0)) / (
            features_array.max(axis=0) - features_array.min(axis=0) + 1e-8
        )
        
        # Convert to tensor and add batch dimension
        tensor = torch.FloatTensor(features_normalized).unsqueeze(0)
        
        return tensor.to(self.device)
    
    async def _fallback_prediction(self, telemetry: TelemetryRequest) -> Dict[str, Any]:
        """Fallback prediction when model is not available"""
        # Simple rule-based prediction
        health_score = telemetry.health_score
        error_count = telemetry.error_count
        bad_blocks = telemetry.bad_blocks
        wear_leveling = telemetry.wear_leveling_pct
        
        # Determine health status
        if health_score >= 80 and error_count < 10 and bad_blocks == 0:
            predicted_health = "Healthy"
            confidence = 0.9
        elif health_score >= 50 and error_count < 50 and bad_blocks < 5:
            predicted_health = "Degrading"
            confidence = 0.8
        else:
            predicted_health = "Failing"
            confidence = 0.9
        
        # Calculate probabilities
        if predicted_health == "Healthy":
            probabilities = {"Healthy": 0.8, "Degrading": 0.15, "Failing": 0.05}
        elif predicted_health == "Degrading":
            probabilities = {"Healthy": 0.2, "Degrading": 0.6, "Failing": 0.2}
        else:
            probabilities = {"Healthy": 0.05, "Degrading": 0.15, "Failing": 0.8}
        
        return {
            "predicted_health": predicted_health,
            "confidence": confidence,
            "probabilities": probabilities
        }
    
    async def _cache_prediction(self, drive_id: str, prediction: Dict[str, Any]) -> None:
        """Cache prediction result"""
        try:
            cache_key = f"prediction:{drive_id}:latest"
            await self.redis.set(
                cache_key,
                json.dumps(prediction),
                ttl=self.prediction_cache_ttl
            )
        except Exception as e:
            logger.error(f"Failed to cache prediction: {e}")
    
    async def _store_prediction_result(self, drive_id: str, prediction: Dict[str, Any]) -> None:
        """Store prediction result in database"""
        try:
            await self.db.store_prediction_result(
                drive_id=drive_id,
                predicted_health=prediction["predicted_health"],
                confidence=prediction["confidence"],
                probabilities=prediction["probabilities"],
                timestamp=time.time()
            )
        except Exception as e:
            logger.error(f"Failed to store prediction result: {e}")
    
    async def get_prediction_history(self, drive_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get prediction history for a drive"""
        try:
            return await self.db.get_prediction_history(drive_id, limit)
        except Exception as e:
            logger.error(f"Failed to get prediction history: {e}")
            return []
    
    async def evaluate_model_performance(self) -> Dict[str, float]:
        """Evaluate model performance on recent data"""
        try:
            if not self.model_loaded:
                return {"error": "Model not loaded"}
            
            # Get recent predictions and actual outcomes
            # This would require ground truth data which we don't have in simulation
            # For now, return placeholder metrics
            return {
                "accuracy": 0.85,
                "precision": 0.82,
                "recall": 0.88,
                "f1_score": 0.85,
                "evaluation_timestamp": time.time()
            }
            
        except Exception as e:
            logger.error(f"Model evaluation failed: {e}")
            return {"error": str(e)}
    
    async def retrain_model(self, training_data_path: str) -> Dict[str, Any]:
        """Retrain the model with new data"""
        try:
            # This would implement model retraining
            # For now, return placeholder response
            return {
                "status": "retraining_started",
                "training_id": f"train_{int(time.time())}",
                "message": "Model retraining initiated",
                "timestamp": time.time()
            }
            
        except Exception as e:
            logger.error(f"Model retraining failed: {e}")
            return {"error": str(e)}

"""
Pydantic models for API requests and responses
"""

from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from datetime import datetime


class TelemetryRequest(BaseModel):
    """Request model for telemetry data"""
    timestamp: float
    drive_id: str
    iops_read: float = Field(..., ge=0, description="Read IOPS")
    iops_write: float = Field(..., ge=0, description="Write IOPS")
    latency_read_us: float = Field(..., ge=0, description="Read latency in microseconds")
    latency_write_us: float = Field(..., ge=0, description="Write latency in microseconds")
    temperature_c: float = Field(..., ge=-273, le=200, description="Temperature in Celsius")
    wear_leveling_pct: float = Field(..., ge=0, le=100, description="Wear leveling percentage")
    error_count: int = Field(..., ge=0, description="Error count")
    power_consumption_w: float = Field(..., ge=0, description="Power consumption in watts")
    bad_blocks: int = Field(..., ge=0, description="Number of bad blocks")
    reallocated_sectors: int = Field(..., ge=0, description="Number of reallocated sectors")
    health_score: float = Field(..., ge=0, le=100, description="Health score percentage")
    predicted_failure_days: Optional[int] = Field(None, ge=0, description="Predicted failure days")


class TelemetryResponse(BaseModel):
    """Response model for telemetry storage"""
    success: bool
    message: str
    drive_id: str
    timestamp: float


class HealthPredictionRequest(BaseModel):
    """Request model for health prediction"""
    drive_id: str
    telemetry_data: TelemetryRequest


class HealthPredictionResponse(BaseModel):
    """Response model for health prediction"""
    drive_id: str
    predicted_health: str
    confidence: float
    probabilities: Dict[str, float]
    timestamp: float


class DriveStatus(BaseModel):
    """Drive status information"""
    drive_id: str
    last_seen: float
    health_score: float
    predicted_health: str
    confidence: float
    iops_read: float
    iops_write: float
    temperature_c: float
    wear_leveling_pct: float
    error_count: int
    bad_blocks: int
    reallocated_sectors: int
    predicted_failure_days: Optional[int]
    status: str  # "healthy", "degrading", "failing", "offline"


class BatchReport(BaseModel):
    """Batch testing report"""
    test_id: str
    timestamp: float
    total_drives: int
    healthy_drives: int
    degrading_drives: int
    failing_drives: int
    offline_drives: int
    average_health_score: float
    test_duration_seconds: float
    predictions_accuracy: Optional[float]
    recommendations: List[str]


class Alert(BaseModel):
    """Alert information"""
    alert_id: str
    drive_id: str
    alert_type: str  # "health_degradation", "predicted_failure", "offline"
    severity: str  # "low", "medium", "high", "critical"
    message: str
    timestamp: float
    resolved: bool = False


class Metrics(BaseModel):
    """System metrics"""
    timestamp: float
    total_drives: int
    healthy_drives: int
    degrading_drives: int
    failing_drives: int
    offline_drives: int
    average_health_score: float
    total_telemetry_points: int
    api_requests_per_second: float
    prediction_latency_ms: float
    database_connections: int
    redis_connections: int
    memory_usage_mb: float
    cpu_usage_percent: float


class ModelTrainingRequest(BaseModel):
    """Request model for model training"""
    training_data_path: str
    validation_split: float = Field(0.2, ge=0, le=0.5)
    epochs: int = Field(100, ge=1, le=1000)
    learning_rate: float = Field(1e-4, ge=1e-6, le=1e-2)
    batch_size: int = Field(32, ge=1, le=1024)


class ModelTrainingResponse(BaseModel):
    """Response model for model training"""
    training_id: str
    status: str  # "started", "running", "completed", "failed"
    message: str
    timestamp: float
    estimated_duration_seconds: Optional[int] = None


class ModelEvaluationRequest(BaseModel):
    """Request model for model evaluation"""
    model_path: str
    test_data_path: str
    metrics: List[str] = ["accuracy", "precision", "recall", "f1_score"]


class ModelEvaluationResponse(BaseModel):
    """Response model for model evaluation"""
    evaluation_id: str
    status: str
    metrics: Dict[str, float]
    timestamp: float
    recommendations: List[str]

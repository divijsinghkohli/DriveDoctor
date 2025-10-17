"""
FastAPI Backend for DriveDoctor
Main API endpoints for SSD health prediction and telemetry management.
"""

from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import asyncio
import logging
from typing import List, Dict, Optional
import time
import os

from .models import (
    TelemetryRequest,
    TelemetryResponse,
    HealthPredictionRequest,
    HealthPredictionResponse,
    DriveStatus,
    BatchReport
)
from ..services.telemetry_service import TelemetryService
from ..services.prediction_service import PredictionService
from ..services.monitoring_service import MonitoringService
from ..utils.database import get_database
from ..utils.redis_client import get_redis_client

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global services
telemetry_service: Optional[TelemetryService] = None
prediction_service: Optional[PredictionService] = None
monitoring_service: Optional[MonitoringService] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global telemetry_service, prediction_service, monitoring_service
    
    # Initialize services
    logger.info("Initializing DriveDoctor services...")
    
    # Get database and Redis connections
    db = await get_database()
    redis = await get_redis_client()
    
    # Initialize services
    telemetry_service = TelemetryService(db, redis)
    prediction_service = PredictionService()
    monitoring_service = MonitoringService(db, redis)
    
    # Load ML model
    model_path = os.getenv("MODEL_PATH", "/app/models/ssd_health_model.pth")
    if os.path.exists(model_path):
        await prediction_service.load_model(model_path)
        logger.info("ML model loaded successfully")
    else:
        logger.warning(f"Model file not found at {model_path}")
    
    # Start background tasks
    asyncio.create_task(monitoring_service.start_health_monitoring())
    
    yield
    
    # Cleanup
    logger.info("Shutting down DriveDoctor services...")
    if monitoring_service:
        await monitoring_service.stop_health_monitoring()


# Create FastAPI app
app = FastAPI(
    title="DriveDoctor API",
    description="AI-driven SSD diagnostic and testing automation platform",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "services": {
            "telemetry": telemetry_service is not None,
            "prediction": prediction_service is not None,
            "monitoring": monitoring_service is not None
        }
    }


@app.post("/api/telemetry", response_model=TelemetryResponse)
async def receive_telemetry(
    telemetry: TelemetryRequest,
    background_tasks: BackgroundTasks
):
    """Receive and store SSD telemetry data"""
    try:
        # Store telemetry data
        result = await telemetry_service.store_telemetry(telemetry)
        
        # Trigger background prediction
        background_tasks.add_task(
            prediction_service.predict_health_async,
            telemetry.drive_id,
            telemetry
        )
        
        return TelemetryResponse(
            success=True,
            message="Telemetry data stored successfully",
            drive_id=telemetry.drive_id,
            timestamp=result.timestamp
        )
        
    except Exception as e:
        logger.error(f"Failed to store telemetry: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/predict", response_model=HealthPredictionResponse)
async def predict_health(request: HealthPredictionRequest):
    """Predict SSD health from telemetry data"""
    try:
        if not prediction_service:
            raise HTTPException(status_code=503, detail="Prediction service not available")
        
        # Get prediction
        prediction = await prediction_service.predict_health(
            request.drive_id,
            request.telemetry_data
        )
        
        return HealthPredictionResponse(
            drive_id=request.drive_id,
            predicted_health=prediction["predicted_health"],
            confidence=prediction["confidence"],
            probabilities=prediction["probabilities"],
            timestamp=time.time()
        )
        
    except Exception as e:
        logger.error(f"Health prediction failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/drives", response_model=List[DriveStatus])
async def get_drive_statuses():
    """Get status of all monitored drives"""
    try:
        drives = await telemetry_service.get_all_drives()
        return drives
    except Exception as e:
        logger.error(f"Failed to get drive statuses: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/drives/{drive_id}", response_model=DriveStatus)
async def get_drive_status(drive_id: str):
    """Get status of specific drive"""
    try:
        drive = await telemetry_service.get_drive_status(drive_id)
        if not drive:
            raise HTTPException(status_code=404, detail="Drive not found")
        return drive
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get drive status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/drives/{drive_id}/telemetry")
async def get_drive_telemetry(
    drive_id: str,
    limit: int = 100,
    hours: int = 24
):
    """Get telemetry history for a drive"""
    try:
        telemetry_data = await telemetry_service.get_telemetry_history(
            drive_id, limit, hours
        )
        return {
            "drive_id": drive_id,
            "telemetry": telemetry_data,
            "count": len(telemetry_data)
        }
    except Exception as e:
        logger.error(f"Failed to get telemetry history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/reports/batch", response_model=BatchReport)
async def get_batch_report():
    """Get batch testing report"""
    try:
        report = await monitoring_service.generate_batch_report()
        return report
    except Exception as e:
        logger.error(f"Failed to generate batch report: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/reports/batch")
async def trigger_batch_test():
    """Trigger batch testing for all drives"""
    try:
        result = await monitoring_service.trigger_batch_test()
        return {
            "success": True,
            "message": "Batch test triggered",
            "test_id": result.get("test_id"),
            "timestamp": time.time()
        }
    except Exception as e:
        logger.error(f"Failed to trigger batch test: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/metrics")
async def get_metrics():
    """Get Prometheus metrics"""
    try:
        metrics = await monitoring_service.get_metrics()
        return metrics
    except Exception as e:
        logger.error(f"Failed to get metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/alerts")
async def get_alerts():
    """Get active alerts"""
    try:
        alerts = await monitoring_service.get_active_alerts()
        return {"alerts": alerts}
    except Exception as e:
        logger.error(f"Failed to get alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"detail": "Resource not found"}
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

"""
Telemetry Service for storing and retrieving SSD telemetry data
"""

import asyncio
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import json

from ..models.ssd_health_model import SSDTelemetry
from ..api.models import TelemetryRequest, DriveStatus
from ..utils.database import Database
from ..utils.redis_client import RedisClient

logger = logging.getLogger(__name__)


class TelemetryService:
    """Service for managing SSD telemetry data"""
    
    def __init__(self, db: Database, redis: RedisClient):
        self.db = db
        self.redis = redis
        self.cache_ttl = 300  # 5 minutes
    
    async def store_telemetry(self, telemetry: TelemetryRequest) -> TelemetryRequest:
        """Store telemetry data in database and cache"""
        try:
            # Store in database
            await self.db.store_telemetry(telemetry)
            
            # Cache recent data in Redis
            cache_key = f"telemetry:{telemetry.drive_id}:latest"
            await self.redis.set(
                cache_key,
                telemetry.json(),
                ttl=self.cache_ttl
            )
            
            # Update drive status cache
            await self._update_drive_status_cache(telemetry)
            
            logger.info(f"Stored telemetry for drive {telemetry.drive_id}")
            return telemetry
            
        except Exception as e:
            logger.error(f"Failed to store telemetry: {e}")
            raise
    
    async def get_telemetry_history(
        self, 
        drive_id: str, 
        limit: int = 100, 
        hours: int = 24
    ) -> List[Dict[str, Any]]:
        """Get telemetry history for a drive"""
        try:
            # Try cache first
            cache_key = f"telemetry:{drive_id}:history:{hours}h"
            cached_data = await self.redis.get(cache_key)
            
            if cached_data:
                return json.loads(cached_data)
            
            # Get from database
            since = datetime.now() - timedelta(hours=hours)
            telemetry_data = await self.db.get_telemetry_history(
                drive_id, since, limit
            )
            
            # Cache the result
            await self.redis.set(
                cache_key,
                json.dumps(telemetry_data),
                ttl=self.cache_ttl
            )
            
            return telemetry_data
            
        except Exception as e:
            logger.error(f"Failed to get telemetry history: {e}")
            raise
    
    async def get_drive_status(self, drive_id: str) -> Optional[DriveStatus]:
        """Get current status of a drive"""
        try:
            # Try cache first
            cache_key = f"drive_status:{drive_id}"
            cached_status = await self.redis.get(cache_key)
            
            if cached_status:
                status_data = json.loads(cached_status)
                return DriveStatus(**status_data)
            
            # Get from database
            status_data = await self.db.get_drive_status(drive_id)
            
            if status_data:
                # Cache the result
                await self.redis.set(
                    cache_key,
                    json.dumps(status_data),
                    ttl=self.cache_ttl
                )
                
                return DriveStatus(**status_data)
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get drive status: {e}")
            raise
    
    async def get_all_drives(self) -> List[DriveStatus]:
        """Get status of all monitored drives"""
        try:
            # Try cache first
            cache_key = "all_drives_status"
            cached_drives = await self.redis.get(cache_key)
            
            if cached_drives:
                drives_data = json.loads(cached_drives)
                return [DriveStatus(**drive) for drive in drives_data]
            
            # Get from database
            drives_data = await self.db.get_all_drives()
            
            # Cache the result
            await self.redis.set(
                cache_key,
                json.dumps(drives_data),
                ttl=self.cache_ttl
            )
            
            return [DriveStatus(**drive) for drive in drives_data]
            
        except Exception as e:
            logger.error(f"Failed to get all drives: {e}")
            raise
    
    async def _update_drive_status_cache(self, telemetry: TelemetryRequest):
        """Update drive status in cache"""
        try:
            # Determine drive status based on health score
            if telemetry.health_score >= 80:
                status = "healthy"
            elif telemetry.health_score >= 50:
                status = "degrading"
            elif telemetry.health_score >= 20:
                status = "failing"
            else:
                status = "critical"
            
            # Create drive status
            drive_status = {
                "drive_id": telemetry.drive_id,
                "last_seen": telemetry.timestamp,
                "health_score": telemetry.health_score,
                "predicted_health": status,
                "confidence": 0.85,  # Default confidence
                "iops_read": telemetry.iops_read,
                "iops_write": telemetry.iops_write,
                "temperature_c": telemetry.temperature_c,
                "wear_leveling_pct": telemetry.wear_leveling_pct,
                "error_count": telemetry.error_count,
                "bad_blocks": telemetry.bad_blocks,
                "reallocated_sectors": telemetry.reallocated_sectors,
                "predicted_failure_days": telemetry.predicted_failure_days,
                "status": status
            }
            
            # Cache drive status
            cache_key = f"drive_status:{telemetry.drive_id}"
            await self.redis.set(
                cache_key,
                json.dumps(drive_status),
                ttl=self.cache_ttl
            )
            
            # Invalidate all drives cache
            await self.redis.delete("all_drives_status")
            
        except Exception as e:
            logger.error(f"Failed to update drive status cache: {e}")
    
    async def get_telemetry_summary(self, drive_id: str) -> Dict[str, Any]:
        """Get telemetry summary for a drive"""
        try:
            # Get recent telemetry data
            telemetry_data = await self.get_telemetry_history(drive_id, limit=1000)
            
            if not telemetry_data:
                return {"error": "No telemetry data found"}
            
            # Calculate summary statistics
            iops_read_values = [t["iops_read"] for t in telemetry_data]
            iops_write_values = [t["iops_write"] for t in telemetry_data]
            latency_read_values = [t["latency_read_us"] for t in telemetry_data]
            latency_write_values = [t["latency_write_us"] for t in telemetry_data]
            temperature_values = [t["temperature_c"] for t in telemetry_data]
            health_scores = [t["health_score"] for t in telemetry_data]
            
            summary = {
                "drive_id": drive_id,
                "data_points": len(telemetry_data),
                "time_range": {
                    "start": min(t["timestamp"] for t in telemetry_data),
                    "end": max(t["timestamp"] for t in telemetry_data)
                },
                "iops_read": {
                    "current": iops_read_values[-1],
                    "average": sum(iops_read_values) / len(iops_read_values),
                    "min": min(iops_read_values),
                    "max": max(iops_read_values)
                },
                "iops_write": {
                    "current": iops_write_values[-1],
                    "average": sum(iops_write_values) / len(iops_write_values),
                    "min": min(iops_write_values),
                    "max": max(iops_write_values)
                },
                "latency_read_us": {
                    "current": latency_read_values[-1],
                    "average": sum(latency_read_values) / len(latency_read_values),
                    "min": min(latency_read_values),
                    "max": max(latency_read_values)
                },
                "latency_write_us": {
                    "current": latency_write_values[-1],
                    "average": sum(latency_write_values) / len(latency_write_values),
                    "min": min(latency_write_values),
                    "max": max(latency_write_values)
                },
                "temperature_c": {
                    "current": temperature_values[-1],
                    "average": sum(temperature_values) / len(temperature_values),
                    "min": min(temperature_values),
                    "max": max(temperature_values)
                },
                "health_score": {
                    "current": health_scores[-1],
                    "average": sum(health_scores) / len(health_scores),
                    "min": min(health_scores),
                    "max": max(health_scores),
                    "trend": "improving" if health_scores[-1] > health_scores[0] else "degrading"
                }
            }
            
            return summary
            
        except Exception as e:
            logger.error(f"Failed to get telemetry summary: {e}")
            raise

"""
Monitoring Service for system health monitoring and alerting
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json

from ..api.models import BatchReport, Alert, Metrics
from ..utils.database import Database
from ..utils.redis_client import RedisClient

logger = logging.getLogger(__name__)


class MonitoringService:
    """Service for system monitoring and alerting"""
    
    def __init__(self, db: Database, redis: RedisClient):
        self.db = db
        self.redis = redis
        self.monitoring_active = False
        self.alert_thresholds = {
            "health_score": 50,
            "temperature": 70,
            "error_rate": 0.1,
            "wear_leveling": 80
        }
    
    async def start_health_monitoring(self) -> None:
        """Start background health monitoring"""
        self.monitoring_active = True
        logger.info("Started health monitoring service")
        
        while self.monitoring_active:
            try:
                await self._monitor_drives()
                await self._check_alerts()
                await asyncio.sleep(60)  # Check every minute
            except Exception as e:
                logger.error(f"Health monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def stop_health_monitoring(self) -> None:
        """Stop health monitoring"""
        self.monitoring_active = False
        logger.info("Stopped health monitoring service")
    
    async def _monitor_drives(self) -> None:
        """Monitor all drives for health issues"""
        try:
            # Get all drives
            drives = await self.db.get_all_drives()
            
            for drive in drives:
                await self._check_drive_health(drive)
                
        except Exception as e:
            logger.error(f"Drive monitoring failed: {e}")
    
    async def _check_drive_health(self, drive: Dict[str, Any]) -> None:
        """Check individual drive health"""
        try:
            drive_id = drive["drive_id"]
            health_score = drive.get("health_score", 100)
            temperature = drive.get("temperature_c", 0)
            error_count = drive.get("error_count", 0)
            wear_leveling = drive.get("wear_leveling_pct", 0)
            
            # Check for alerts
            alerts = []
            
            if health_score < self.alert_thresholds["health_score"]:
                alerts.append({
                    "type": "health_degradation",
                    "severity": "high" if health_score < 20 else "medium",
                    "message": f"Drive {drive_id} health score is {health_score:.1f}%"
                })
            
            if temperature > self.alert_thresholds["temperature"]:
                alerts.append({
                    "type": "high_temperature",
                    "severity": "medium",
                    "message": f"Drive {drive_id} temperature is {temperature:.1f}°C"
                })
            
            if error_count > 100:
                alerts.append({
                    "type": "high_error_count",
                    "severity": "high",
                    "message": f"Drive {drive_id} has {error_count} errors"
                })
            
            if wear_leveling > self.alert_thresholds["wear_leveling"]:
                alerts.append({
                    "type": "high_wear_leveling",
                    "severity": "medium",
                    "message": f"Drive {drive_id} wear leveling is {wear_leveling:.1f}%"
                })
            
            # Store alerts
            for alert in alerts:
                await self._create_alert(drive_id, alert)
                
        except Exception as e:
            logger.error(f"Drive health check failed: {e}")
    
    async def _create_alert(self, drive_id: str, alert_data: Dict[str, Any]) -> None:
        """Create a new alert"""
        try:
            alert = {
                "alert_id": f"alert_{int(time.time())}_{drive_id}",
                "drive_id": drive_id,
                "alert_type": alert_data["type"],
                "severity": alert_data["severity"],
                "message": alert_data["message"],
                "timestamp": time.time(),
                "resolved": False
            }
            
            # Store in database
            await self.db.store_alert(alert)
            
            # Cache in Redis
            cache_key = f"alert:{alert['alert_id']}"
            await self.redis.set(cache_key, json.dumps(alert), ttl=86400)  # 24 hours
            
            logger.warning(f"Alert created: {alert['message']}")
            
        except Exception as e:
            logger.error(f"Failed to create alert: {e}")
    
    async def _check_alerts(self) -> None:
        """Check for alert conditions"""
        try:
            # Get recent alerts
            recent_alerts = await self.db.get_recent_alerts(hours=1)
            
            # Check for alert escalation
            for alert in recent_alerts:
                if not alert.get("resolved", False):
                    await self._escalate_alert(alert)
                    
        except Exception as e:
            logger.error(f"Alert checking failed: {e}")
    
    async def _escalate_alert(self, alert: Dict[str, Any]) -> None:
        """Escalate unresolved alerts"""
        try:
            # Check if alert is old enough to escalate
            alert_age = time.time() - alert["timestamp"]
            
            if alert_age > 3600:  # 1 hour
                # Escalate to higher severity
                new_severity = "critical" if alert["severity"] == "high" else "high"
                
                await self.db.update_alert_severity(
                    alert["alert_id"], 
                    new_severity
                )
                
                logger.warning(f"Alert escalated: {alert['alert_id']}")
                
        except Exception as e:
            logger.error(f"Alert escalation failed: {e}")
    
    async def get_active_alerts(self) -> List[Alert]:
        """Get all active alerts"""
        try:
            alerts_data = await self.db.get_active_alerts()
            return [Alert(**alert) for alert in alerts_data]
        except Exception as e:
            logger.error(f"Failed to get active alerts: {e}")
            return []
    
    async def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an alert"""
        try:
            success = await self.db.resolve_alert(alert_id)
            if success:
                logger.info(f"Alert resolved: {alert_id}")
            return success
        except Exception as e:
            logger.error(f"Failed to resolve alert: {e}")
            return False
    
    async def generate_batch_report(self) -> BatchReport:
        """Generate batch testing report"""
        try:
            # Get all drives
            drives = await self.db.get_all_drives()
            
            # Calculate statistics
            total_drives = len(drives)
            healthy_drives = sum(1 for d in drives if d.get("health_score", 0) >= 80)
            degrading_drives = sum(1 for d in drives if 50 <= d.get("health_score", 0) < 80)
            failing_drives = sum(1 for d in drives if d.get("health_score", 0) < 50)
            offline_drives = sum(1 for d in drives if d.get("status") == "offline")
            
            # Calculate average health score
            health_scores = [d.get("health_score", 0) for d in drives if d.get("health_score")]
            avg_health_score = sum(health_scores) / len(health_scores) if health_scores else 0
            
            # Generate recommendations
            recommendations = []
            if failing_drives > 0:
                recommendations.append(f"Replace {failing_drives} failing drives immediately")
            if degrading_drives > total_drives * 0.3:
                recommendations.append("High number of degrading drives - investigate workload")
            if avg_health_score < 70:
                recommendations.append("Overall health score is low - consider maintenance")
            
            report = BatchReport(
                test_id=f"batch_{int(time.time())}",
                timestamp=time.time(),
                total_drives=total_drives,
                healthy_drives=healthy_drives,
                degrading_drives=degrading_drives,
                failing_drives=failing_drives,
                offline_drives=offline_drives,
                average_health_score=avg_health_score,
                test_duration_seconds=3600,  # 1 hour default
                predictions_accuracy=0.85,  # Placeholder
                recommendations=recommendations
            )
            
            return report
            
        except Exception as e:
            logger.error(f"Failed to generate batch report: {e}")
            raise
    
    async def trigger_batch_test(self) -> Dict[str, Any]:
        """Trigger batch testing for all drives"""
        try:
            test_id = f"batch_test_{int(time.time())}"
            
            # Start batch test
            await self.db.start_batch_test(test_id)
            
            # Simulate batch test execution
            await asyncio.sleep(1)  # Simulate test time
            
            # Complete batch test
            await self.db.complete_batch_test(test_id)
            
            return {
                "test_id": test_id,
                "status": "completed",
                "timestamp": time.time()
            }
            
        except Exception as e:
            logger.error(f"Batch test failed: {e}")
            raise
    
    async def get_metrics(self) -> Metrics:
        """Get system metrics"""
        try:
            # Get drive statistics
            drives = await self.db.get_all_drives()
            total_drives = len(drives)
            healthy_drives = sum(1 for d in drives if d.get("health_score", 0) >= 80)
            degrading_drives = sum(1 for d in drives if 50 <= d.get("health_score", 0) < 80)
            failing_drives = sum(1 for d in drives if d.get("health_score", 0) < 50)
            offline_drives = sum(1 for d in drives if d.get("status") == "offline")
            
            # Calculate average health score
            health_scores = [d.get("health_score", 0) for d in drives if d.get("health_score")]
            avg_health_score = sum(health_scores) / len(health_scores) if health_scores else 0
            
            # Get telemetry count
            total_telemetry = await self.db.get_telemetry_count()
            
            # Get system metrics (placeholder values)
            metrics = Metrics(
                timestamp=time.time(),
                total_drives=total_drives,
                healthy_drives=healthy_drives,
                degrading_drives=degrading_drives,
                failing_drives=failing_drives,
                offline_drives=offline_drives,
                average_health_score=avg_health_score,
                total_telemetry_points=total_telemetry,
                api_requests_per_second=10.5,  # Placeholder
                prediction_latency_ms=50.0,  # Placeholder
                database_connections=5,  # Placeholder
                redis_connections=3,  # Placeholder
                memory_usage_mb=512.0,  # Placeholder
                cpu_usage_percent=25.0  # Placeholder
            )
            
            return metrics
            
        except Exception as e:
            logger.error(f"Failed to get metrics: {e}")
            raise

"""
Database utilities for PostgreSQL operations
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import asyncpg
import json

logger = logging.getLogger(__name__)


class Database:
    """PostgreSQL database operations"""
    
    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        self.pool: Optional[asyncpg.Pool] = None
    
    async def connect(self) -> None:
        """Create database connection pool"""
        try:
            self.pool = await asyncpg.create_pool(
                self.connection_string,
                min_size=5,
                max_size=20,
                command_timeout=60
            )
            logger.info("Database connection pool created")
        except Exception as e:
            logger.error(f"Failed to create database pool: {e}")
            raise
    
    async def close(self) -> None:
        """Close database connection pool"""
        if self.pool:
            await self.pool.close()
            logger.info("Database connection pool closed")
    
    async def execute_query(self, query: str, *args) -> List[Dict[str, Any]]:
        """Execute a query and return results"""
        async with self.pool.acquire() as conn:
            try:
                rows = await conn.fetch(query, *args)
                return [dict(row) for row in rows]
            except Exception as e:
                logger.error(f"Query execution failed: {e}")
                raise
    
    async def execute_command(self, command: str, *args) -> None:
        """Execute a command without returning results"""
        async with self.pool.acquire() as conn:
            try:
                await conn.execute(command, *args)
            except Exception as e:
                logger.error(f"Command execution failed: {e}")
                raise
    
    async def store_telemetry(self, telemetry: Dict[str, Any]) -> None:
        """Store telemetry data"""
        query = """
        INSERT INTO telemetry_data (
            timestamp, drive_id, iops_read, iops_write, latency_read_us,
            latency_write_us, temperature_c, wear_leveling_pct, error_count,
            power_consumption_w, bad_blocks, reallocated_sectors, health_score,
            predicted_failure_days
        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
        """
        
        await self.execute_command(
            query,
            telemetry["timestamp"],
            telemetry["drive_id"],
            telemetry["iops_read"],
            telemetry["iops_write"],
            telemetry["latency_read_us"],
            telemetry["latency_write_us"],
            telemetry["temperature_c"],
            telemetry["wear_leveling_pct"],
            telemetry["error_count"],
            telemetry["power_consumption_w"],
            telemetry["bad_blocks"],
            telemetry["reallocated_sectors"],
            telemetry["health_score"],
            telemetry.get("predicted_failure_days")
        )
    
    async def get_telemetry_history(
        self, 
        drive_id: str, 
        since: datetime, 
        limit: int
    ) -> List[Dict[str, Any]]:
        """Get telemetry history for a drive"""
        query = """
        SELECT * FROM telemetry_data 
        WHERE drive_id = $1 AND timestamp >= $2 
        ORDER BY timestamp DESC 
        LIMIT $3
        """
        
        return await self.execute_query(query, drive_id, since, limit)
    
    async def get_drive_status(self, drive_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of a drive"""
        query = """
        SELECT 
            drive_id,
            MAX(timestamp) as last_seen,
            (SELECT health_score FROM telemetry_data 
             WHERE drive_id = $1 ORDER BY timestamp DESC LIMIT 1) as health_score,
            (SELECT iops_read FROM telemetry_data 
             WHERE drive_id = $1 ORDER BY timestamp DESC LIMIT 1) as iops_read,
            (SELECT iops_write FROM telemetry_data 
             WHERE drive_id = $1 ORDER BY timestamp DESC LIMIT 1) as iops_write,
            (SELECT temperature_c FROM telemetry_data 
             WHERE drive_id = $1 ORDER BY timestamp DESC LIMIT 1) as temperature_c,
            (SELECT wear_leveling_pct FROM telemetry_data 
             WHERE drive_id = $1 ORDER BY timestamp DESC LIMIT 1) as wear_leveling_pct,
            (SELECT error_count FROM telemetry_data 
             WHERE drive_id = $1 ORDER BY timestamp DESC LIMIT 1) as error_count,
            (SELECT bad_blocks FROM telemetry_data 
             WHERE drive_id = $1 ORDER BY timestamp DESC LIMIT 1) as bad_blocks,
            (SELECT reallocated_sectors FROM telemetry_data 
             WHERE drive_id = $1 ORDER BY timestamp DESC LIMIT 1) as reallocated_sectors,
            (SELECT predicted_failure_days FROM telemetry_data 
             WHERE drive_id = $1 ORDER BY timestamp DESC LIMIT 1) as predicted_failure_days
        FROM telemetry_data 
        WHERE drive_id = $1
        GROUP BY drive_id
        """
        
        results = await self.execute_query(query, drive_id)
        return results[0] if results else None
    
    async def get_all_drives(self) -> List[Dict[str, Any]]:
        """Get status of all drives"""
        query = """
        SELECT DISTINCT ON (drive_id)
            drive_id,
            MAX(timestamp) as last_seen,
            (SELECT health_score FROM telemetry_data t2 
             WHERE t2.drive_id = t1.drive_id ORDER BY timestamp DESC LIMIT 1) as health_score,
            (SELECT iops_read FROM telemetry_data t2 
             WHERE t2.drive_id = t1.drive_id ORDER BY timestamp DESC LIMIT 1) as iops_read,
            (SELECT iops_write FROM telemetry_data t2 
             WHERE t2.drive_id = t1.drive_id ORDER BY timestamp DESC LIMIT 1) as iops_write,
            (SELECT temperature_c FROM telemetry_data t2 
             WHERE t2.drive_id = t1.drive_id ORDER BY timestamp DESC LIMIT 1) as temperature_c,
            (SELECT wear_leveling_pct FROM telemetry_data t2 
             WHERE t2.drive_id = t1.drive_id ORDER BY timestamp DESC LIMIT 1) as wear_leveling_pct,
            (SELECT error_count FROM telemetry_data t2 
             WHERE t2.drive_id = t1.drive_id ORDER BY timestamp DESC LIMIT 1) as error_count,
            (SELECT bad_blocks FROM telemetry_data t2 
             WHERE t2.drive_id = t1.drive_id ORDER BY timestamp DESC LIMIT 1) as bad_blocks,
            (SELECT reallocated_sectors FROM telemetry_data t2 
             WHERE t2.drive_id = t1.drive_id ORDER BY timestamp DESC LIMIT 1) as reallocated_sectors,
            (SELECT predicted_failure_days FROM telemetry_data t2 
             WHERE t2.drive_id = t1.drive_id ORDER BY timestamp DESC LIMIT 1) as predicted_failure_days
        FROM telemetry_data t1
        GROUP BY drive_id
        ORDER BY drive_id, last_seen DESC
        """
        
        return await self.execute_query(query)
    
    async def store_prediction_result(
        self, 
        drive_id: str, 
        predicted_health: str, 
        confidence: float, 
        probabilities: Dict[str, float], 
        timestamp: float
    ) -> None:
        """Store prediction result"""
        query = """
        INSERT INTO prediction_results (
            drive_id, predicted_health, confidence, probabilities, timestamp
        ) VALUES ($1, $2, $3, $4, $5)
        """
        
        await self.execute_command(
            query,
            drive_id,
            predicted_health,
            confidence,
            json.dumps(probabilities),
            timestamp
        )
    
    async def get_prediction_history(self, drive_id: str, limit: int) -> List[Dict[str, Any]]:
        """Get prediction history for a drive"""
        query = """
        SELECT * FROM prediction_results 
        WHERE drive_id = $1 
        ORDER BY timestamp DESC 
        LIMIT $2
        """
        
        return await self.execute_query(query, drive_id, limit)
    
    async def store_alert(self, alert: Dict[str, Any]) -> None:
        """Store alert"""
        query = """
        INSERT INTO alerts (
            alert_id, drive_id, alert_type, severity, message, timestamp, resolved
        ) VALUES ($1, $2, $3, $4, $5, $6, $7)
        """
        
        await self.execute_command(
            query,
            alert["alert_id"],
            alert["drive_id"],
            alert["alert_type"],
            alert["severity"],
            alert["message"],
            alert["timestamp"],
            alert["resolved"]
        )
    
    async def get_recent_alerts(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Get recent alerts"""
        since = datetime.now() - timedelta(hours=hours)
        query = """
        SELECT * FROM alerts 
        WHERE timestamp >= $1 
        ORDER BY timestamp DESC
        """
        
        return await self.execute_query(query, since)
    
    async def get_active_alerts(self) -> List[Dict[str, Any]]:
        """Get active alerts"""
        query = """
        SELECT * FROM alerts 
        WHERE resolved = false 
        ORDER BY timestamp DESC
        """
        
        return await self.execute_query(query)
    
    async def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an alert"""
        query = """
        UPDATE alerts 
        SET resolved = true 
        WHERE alert_id = $1
        """
        
        try:
            await self.execute_command(query, alert_id)
            return True
        except Exception as e:
            logger.error(f"Failed to resolve alert: {e}")
            return False
    
    async def update_alert_severity(self, alert_id: str, new_severity: str) -> None:
        """Update alert severity"""
        query = """
        UPDATE alerts 
        SET severity = $1 
        WHERE alert_id = $2
        """
        
        await self.execute_command(query, new_severity, alert_id)
    
    async def get_telemetry_count(self) -> int:
        """Get total telemetry count"""
        query = "SELECT COUNT(*) as count FROM telemetry_data"
        result = await self.execute_query(query)
        return result[0]["count"] if result else 0
    
    async def start_batch_test(self, test_id: str) -> None:
        """Start batch test"""
        query = """
        INSERT INTO batch_tests (test_id, start_time, status) 
        VALUES ($1, $2, 'running')
        """
        
        await self.execute_command(query, test_id, datetime.now())
    
    async def complete_batch_test(self, test_id: str) -> None:
        """Complete batch test"""
        query = """
        UPDATE batch_tests 
        SET end_time = $1, status = 'completed' 
        WHERE test_id = $2
        """
        
        await self.execute_command(query, datetime.now(), test_id)


# Global database instance
_database: Optional[Database] = None


async def get_database() -> Database:
    """Get database instance"""
    global _database
    
    if _database is None:
        connection_string = "postgresql://drivedoctor:drivedoctor_pass@localhost:5432/drivedoctor"
        _database = Database(connection_string)
        await _database.connect()
    
    return _database

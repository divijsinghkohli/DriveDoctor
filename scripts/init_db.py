#!/usr/bin/env python3
"""
Database initialization script for DriveDoctor
"""

import asyncio
import asyncpg
import os
import sys
from pathlib import Path

# Add backend to path
sys.path.append(str(Path(__file__).parent.parent / "backend"))

from backend.utils.database import Database


async def init_database():
    """Initialize the database with schema and sample data"""
    
    # Database connection parameters
    DATABASE_URL = os.getenv(
        "DATABASE_URL", 
        "postgresql://drivedoctor:drivedoctor_pass@localhost:5432/drivedoctor"
    )
    
    try:
        print("Connecting to database...")
        conn = await asyncpg.connect(DATABASE_URL)
        
        print("Creating database schema...")
        
        # Read and execute schema file
        schema_path = Path(__file__).parent.parent / "backend" / "database" / "schema.sql"
        with open(schema_path, 'r') as f:
            schema_sql = f.read()
        
        await conn.execute(schema_sql)
        
        print("Database schema created successfully!")
        
        # Insert sample data
        print("Inserting sample data...")
        
        # Sample telemetry data
        sample_telemetry = [
            {
                "timestamp": 1234567890.0 + i * 3600,  # Hourly data
                "drive_id": f"ssd_{i % 5 + 1:03d}",
                "iops_read": 1000.0 + i * 10,
                "iops_write": 800.0 + i * 8,
                "latency_read_us": 50.0 + i * 0.5,
                "latency_write_us": 100.0 + i * 1.0,
                "temperature_c": 45.0 + i * 0.1,
                "wear_leveling_pct": 10.0 + i * 0.1,
                "error_count": 5 + i,
                "power_consumption_w": 5.0 + i * 0.01,
                "bad_blocks": 0,
                "reallocated_sectors": 0,
                "health_score": 85.0 - i * 0.5,
                "predicted_failure_days": None if i < 10 else 30 - i
            }
            for i in range(100)
        ]
        
        # Insert sample telemetry
        for telemetry in sample_telemetry:
            await conn.execute("""
                INSERT INTO telemetry_data (
                    timestamp, drive_id, iops_read, iops_write, latency_read_us,
                    latency_write_us, temperature_c, wear_leveling_pct, error_count,
                    power_consumption_w, bad_blocks, reallocated_sectors, health_score,
                    predicted_failure_days
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
            """, 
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
                telemetry["predicted_failure_days"]
            )
        
        print(f"Inserted {len(sample_telemetry)} sample telemetry records")
        
        # Insert sample alerts
        sample_alerts = [
            {
                "alert_id": f"alert_{i:03d}",
                "drive_id": f"ssd_{i % 5 + 1:03d}",
                "alert_type": "health_degradation" if i % 3 == 0 else "high_temperature",
                "severity": "high" if i % 2 == 0 else "medium",
                "message": f"Drive ssd_{i % 5 + 1:03d} showing signs of degradation",
                "timestamp": 1234567890.0 + i * 3600,
                "resolved": i % 4 == 0
            }
            for i in range(20)
        ]
        
        for alert in sample_alerts:
            await conn.execute("""
                INSERT INTO alerts (
                    alert_id, drive_id, alert_type, severity, message, timestamp, resolved
                ) VALUES ($1, $2, $3, $4, $5, $6, $7)
            """,
                alert["alert_id"],
                alert["drive_id"],
                alert["alert_type"],
                alert["severity"],
                alert["message"],
                alert["timestamp"],
                alert["resolved"]
            )
        
        print(f"Inserted {len(sample_alerts)} sample alerts")
        
        # Insert sample system metrics
        sample_metrics = [
            {
                "timestamp": 1234567890.0 + i * 3600,
                "total_drives": 5,
                "healthy_drives": 3,
                "degrading_drives": 1,
                "failing_drives": 1,
                "offline_drives": 0,
                "average_health_score": 75.0 - i * 0.5,
                "total_telemetry_points": 1000 + i * 100,
                "api_requests_per_second": 10.0 + i * 0.1,
                "prediction_latency_ms": 50.0 + i * 0.5,
                "database_connections": 5,
                "redis_connections": 3,
                "memory_usage_mb": 512.0 + i * 1.0,
                "cpu_usage_percent": 25.0 + i * 0.1
            }
            for i in range(24)  # 24 hours of metrics
        ]
        
        for metrics in sample_metrics:
            await conn.execute("""
                INSERT INTO system_metrics (
                    timestamp, total_drives, healthy_drives, degrading_drives,
                    failing_drives, offline_drives, average_health_score,
                    total_telemetry_points, api_requests_per_second,
                    prediction_latency_ms, database_connections, redis_connections,
                    memory_usage_mb, cpu_usage_percent
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
            """,
                metrics["timestamp"],
                metrics["total_drives"],
                metrics["healthy_drives"],
                metrics["degrading_drives"],
                metrics["failing_drives"],
                metrics["offline_drives"],
                metrics["average_health_score"],
                metrics["total_telemetry_points"],
                metrics["api_requests_per_second"],
                metrics["prediction_latency_ms"],
                metrics["database_connections"],
                metrics["redis_connections"],
                metrics["memory_usage_mb"],
                metrics["cpu_usage_percent"]
            )
        
        print(f"Inserted {len(sample_metrics)} sample system metrics")
        
        await conn.close()
        print("Database initialization completed successfully!")
        
    except Exception as e:
        print(f"Error initializing database: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(init_database())

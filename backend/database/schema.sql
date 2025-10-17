-- DriveDoctor Database Schema
-- PostgreSQL schema for SSD telemetry and health prediction data

-- Create database (run as superuser)
-- CREATE DATABASE drivedoctor;
-- CREATE USER drivedoctor WITH PASSWORD 'drivedoctor_pass';
-- GRANT ALL PRIVILEGES ON DATABASE drivedoctor TO drivedoctor;

-- Telemetry data table
CREATE TABLE IF NOT EXISTS telemetry_data (
    id SERIAL PRIMARY KEY,
    timestamp DOUBLE PRECISION NOT NULL,
    drive_id VARCHAR(50) NOT NULL,
    iops_read DOUBLE PRECISION NOT NULL,
    iops_write DOUBLE PRECISION NOT NULL,
    latency_read_us DOUBLE PRECISION NOT NULL,
    latency_write_us DOUBLE PRECISION NOT NULL,
    temperature_c DOUBLE PRECISION NOT NULL,
    wear_leveling_pct DOUBLE PRECISION NOT NULL,
    error_count INTEGER NOT NULL DEFAULT 0,
    power_consumption_w DOUBLE PRECISION NOT NULL,
    bad_blocks INTEGER NOT NULL DEFAULT 0,
    reallocated_sectors INTEGER NOT NULL DEFAULT 0,
    health_score DOUBLE PRECISION NOT NULL,
    predicted_failure_days INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Prediction results table
CREATE TABLE IF NOT EXISTS prediction_results (
    id SERIAL PRIMARY KEY,
    drive_id VARCHAR(50) NOT NULL,
    predicted_health VARCHAR(20) NOT NULL,
    confidence DOUBLE PRECISION NOT NULL,
    probabilities JSONB NOT NULL,
    timestamp DOUBLE PRECISION NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Alerts table
CREATE TABLE IF NOT EXISTS alerts (
    id SERIAL PRIMARY KEY,
    alert_id VARCHAR(100) UNIQUE NOT NULL,
    drive_id VARCHAR(50) NOT NULL,
    alert_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    message TEXT NOT NULL,
    timestamp DOUBLE PRECISION NOT NULL,
    resolved BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Batch tests table
CREATE TABLE IF NOT EXISTS batch_tests (
    id SERIAL PRIMARY KEY,
    test_id VARCHAR(100) UNIQUE NOT NULL,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP,
    status VARCHAR(20) NOT NULL,
    results JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Drive metadata table
CREATE TABLE IF NOT EXISTS drive_metadata (
    id SERIAL PRIMARY KEY,
    drive_id VARCHAR(50) UNIQUE NOT NULL,
    model VARCHAR(100),
    capacity_gb BIGINT,
    interface VARCHAR(20),
    firmware_version VARCHAR(50),
    manufacturer VARCHAR(50),
    first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) DEFAULT 'active'
);

-- Model training history table
CREATE TABLE IF NOT EXISTS model_training (
    id SERIAL PRIMARY KEY,
    training_id VARCHAR(100) UNIQUE NOT NULL,
    model_path VARCHAR(255) NOT NULL,
    training_data_path VARCHAR(255) NOT NULL,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP,
    status VARCHAR(20) NOT NULL,
    metrics JSONB,
    hyperparameters JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- System metrics table
CREATE TABLE IF NOT EXISTS system_metrics (
    id SERIAL PRIMARY KEY,
    timestamp DOUBLE PRECISION NOT NULL,
    total_drives INTEGER NOT NULL,
    healthy_drives INTEGER NOT NULL,
    degrading_drives INTEGER NOT NULL,
    failing_drives INTEGER NOT NULL,
    offline_drives INTEGER NOT NULL,
    average_health_score DOUBLE PRECISION NOT NULL,
    total_telemetry_points BIGINT NOT NULL,
    api_requests_per_second DOUBLE PRECISION,
    prediction_latency_ms DOUBLE PRECISION,
    database_connections INTEGER,
    redis_connections INTEGER,
    memory_usage_mb DOUBLE PRECISION,
    cpu_usage_percent DOUBLE PRECISION,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_telemetry_drive_id ON telemetry_data(drive_id);
CREATE INDEX IF NOT EXISTS idx_telemetry_timestamp ON telemetry_data(timestamp);
CREATE INDEX IF NOT EXISTS idx_telemetry_drive_timestamp ON telemetry_data(drive_id, timestamp);

CREATE INDEX IF NOT EXISTS idx_prediction_drive_id ON prediction_results(drive_id);
CREATE INDEX IF NOT EXISTS idx_prediction_timestamp ON prediction_results(timestamp);

CREATE INDEX IF NOT EXISTS idx_alerts_drive_id ON alerts(drive_id);
CREATE INDEX IF NOT EXISTS idx_alerts_timestamp ON alerts(timestamp);
CREATE INDEX IF NOT EXISTS idx_alerts_resolved ON alerts(resolved);

CREATE INDEX IF NOT EXISTS idx_batch_tests_test_id ON batch_tests(test_id);
CREATE INDEX IF NOT EXISTS idx_batch_tests_status ON batch_tests(status);

CREATE INDEX IF NOT EXISTS idx_drive_metadata_drive_id ON drive_metadata(drive_id);
CREATE INDEX IF NOT EXISTS idx_drive_metadata_status ON drive_metadata(status);

CREATE INDEX IF NOT EXISTS idx_model_training_training_id ON model_training(training_id);
CREATE INDEX IF NOT EXISTS idx_model_training_status ON model_training(status);

CREATE INDEX IF NOT EXISTS idx_system_metrics_timestamp ON system_metrics(timestamp);

-- Create views for common queries
CREATE OR REPLACE VIEW drive_health_summary AS
SELECT 
    drive_id,
    MAX(timestamp) as last_seen,
    (SELECT health_score FROM telemetry_data t2 
     WHERE t2.drive_id = t1.drive_id ORDER BY timestamp DESC LIMIT 1) as current_health_score,
    (SELECT predicted_health FROM prediction_results p 
     WHERE p.drive_id = t1.drive_id ORDER BY timestamp DESC LIMIT 1) as predicted_health,
    (SELECT confidence FROM prediction_results p 
     WHERE p.drive_id = t1.drive_id ORDER BY timestamp DESC LIMIT 1) as confidence,
    COUNT(*) as telemetry_points,
    AVG(health_score) as avg_health_score,
    MIN(health_score) as min_health_score,
    MAX(health_score) as max_health_score,
    AVG(temperature_c) as avg_temperature,
    MAX(temperature_c) as max_temperature,
    SUM(error_count) as total_errors,
    MAX(bad_blocks) as max_bad_blocks,
    MAX(reallocated_sectors) as max_reallocated_sectors
FROM telemetry_data t1
GROUP BY drive_id;

-- Create view for alert summary
CREATE OR REPLACE VIEW alert_summary AS
SELECT 
    drive_id,
    COUNT(*) as total_alerts,
    COUNT(CASE WHEN resolved = false THEN 1 END) as active_alerts,
    COUNT(CASE WHEN severity = 'critical' THEN 1 END) as critical_alerts,
    COUNT(CASE WHEN severity = 'high' THEN 1 END) as high_alerts,
    COUNT(CASE WHEN severity = 'medium' THEN 1 END) as medium_alerts,
    COUNT(CASE WHEN severity = 'low' THEN 1 END) as low_alerts,
    MAX(timestamp) as last_alert_time
FROM alerts
GROUP BY drive_id;

-- Create function to clean old data
CREATE OR REPLACE FUNCTION clean_old_telemetry_data(retention_days INTEGER DEFAULT 30)
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM telemetry_data 
    WHERE timestamp < EXTRACT(EPOCH FROM NOW() - INTERVAL '1 day' * retention_days);
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Create function to get drive health trend
CREATE OR REPLACE FUNCTION get_drive_health_trend(
    p_drive_id VARCHAR(50),
    p_hours INTEGER DEFAULT 24
)
RETURNS TABLE (
    timestamp DOUBLE PRECISION,
    health_score DOUBLE PRECISION,
    temperature_c DOUBLE PRECISION,
    error_count INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        t.timestamp,
        t.health_score,
        t.temperature_c,
        t.error_count
    FROM telemetry_data t
    WHERE t.drive_id = p_drive_id
    AND t.timestamp >= EXTRACT(EPOCH FROM NOW() - INTERVAL '1 hour' * p_hours)
    ORDER BY t.timestamp DESC;
END;
$$ LANGUAGE plpgsql;

-- Insert sample drive metadata
INSERT INTO drive_metadata (drive_id, model, capacity_gb, interface, firmware_version, manufacturer)
VALUES 
    ('ssd_001', 'Samsung 980 PRO', 1000, 'NVMe', '5B2QGXA7', 'Samsung'),
    ('ssd_002', 'WD Black SN850', 2000, 'NVMe', '613100WD', 'Western Digital'),
    ('ssd_003', 'Crucial P5 Plus', 1000, 'NVMe', 'P5CR301', 'Crucial'),
    ('ssd_004', 'Seagate FireCuda 530', 2000, 'NVMe', 'ST2000FM001', 'Seagate'),
    ('ssd_005', 'Kingston KC3000', 1000, 'NVMe', 'S5FK0103', 'Kingston')
ON CONFLICT (drive_id) DO NOTHING;

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO drivedoctor;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO drivedoctor;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO drivedoctor;

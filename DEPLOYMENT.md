# DriveDoctor Deployment Guide

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- Git
- Make (optional, for convenience commands)

### 1. Clone and Setup
```bash
git clone <repository-url>
cd DriveDoctor
```

### 2. Start the Platform
```bash
# Using Make (recommended)
make quick-start

# Or manually
docker-compose up -d
```

### 3. Access Services
- **Frontend**: http://localhost:3000
- **API**: http://localhost:8000
- **Grafana**: http://localhost:3001 (admin/admin)
- **Jenkins**: http://localhost:8080
- **Prometheus**: http://localhost:9090

## 🏗️ Architecture Overview

```
┌────────────────────────────┐
│        Jenkins CI/CD        │
│  - Triggers retraining jobs │
│  - Runs API + model tests   │
│  - Orchestrates Docker runs │
└──────────────┬──────────────┘
               │
  Webhooks / Scheduled Jobs
               │
┌────────────────────┐       ┌──────────────────────────────┐
│  FastAPI Backend   │◄─────►│     PostgreSQL + Redis       │
│ - Model inference  │       │ - Stores telemetry + results │
│ - REST endpoints   │       │ - Cache recent drive data    │
└────────────────────┘       └──────────────────────────────┘
         │
   Prometheus Metrics
         │
┌──────────────────────────────┐
│         Grafana UI           │
│ - Live SSD health dashboards │
│ - Failure alert visualizer   │
│ - Drill-down telemetry plots │
└──────────────────────────────┘
         │
┌──────────────────────────────┐
│  SSD Simulation Engine       │
│ - Synthetic telemetry (fio)  │
│ - Workload stress tests      │
│ - Data streaming to backend  │
└──────────────────────────────┘
```

## 📊 Key Features

### AI-Powered Health Prediction
- **PyTorch CNN Model**: Analyzes telemetry sequences to predict drive health
- **Real-time Inference**: <100ms prediction latency
- **Health States**: Healthy, Degrading, Failing with confidence scores

### Comprehensive Monitoring
- **Live Dashboards**: Real-time SSD health visualization
- **Performance Metrics**: IOPS, latency, temperature trends
- **Alert System**: Automated notifications for degradation

### Automated Testing
- **CI/CD Pipeline**: Jenkins automation with Docker
- **Regression Tests**: Model accuracy and API performance validation
- **Performance Benchmarks**: Load testing and scalability validation

## 🛠️ Development

### Local Development
```bash
# Start development environment
make dev

# Run tests
make test

# Format code
make format

# Run linting
make lint
```

### Testing
```bash
# Unit tests
pytest tests/unit/

# Integration tests
pytest tests/integration/

# Performance tests
pytest tests/performance/

# Full test suite
make test
```

## 🔧 Configuration

### Environment Variables
```bash
# Database
DATABASE_URL=postgresql://drivedoctor:drivedoctor_pass@postgres:5432/drivedoctor
REDIS_URL=redis://redis:6379

# API
API_URL=http://localhost:8000
GRAFANA_URL=http://localhost:3001

# Model
MODEL_PATH=/app/models/ssd_health_model.pth
```

### Docker Services
- **Backend**: FastAPI application with ML model
- **Frontend**: React dashboard
- **Database**: PostgreSQL with telemetry schema
- **Cache**: Redis for performance optimization
- **Monitoring**: Prometheus + Grafana
- **CI/CD**: Jenkins automation
- **Simulator**: SSD telemetry generation

## 📈 Monitoring & Observability

### Grafana Dashboards
- **SSD Health Overview**: Drive status and health scores
- **Performance Metrics**: IOPS, latency, temperature trends
- **System Metrics**: API performance, resource utilization
- **Alert Management**: Active alerts and resolution tracking

### Prometheus Metrics
- `drivedoctor_healthy_drives`: Number of healthy drives
- `drivedoctor_degrading_drives`: Number of degrading drives
- `drivedoctor_failing_drives`: Number of failing drives
- `drivedoctor_api_requests_total`: API request counter
- `drivedoctor_prediction_latency_ms`: ML prediction latency

## 🚨 Alerting

### Alert Types
- **Health Degradation**: Drive health score below threshold
- **High Temperature**: Temperature exceeds safe limits
- **Error Rate**: Excessive error counts
- **Wear Leveling**: High wear leveling percentage

### Alert Severity
- **Critical**: Immediate action required
- **High**: Attention needed within hours
- **Medium**: Monitor and investigate
- **Low**: Informational

## 🔄 CI/CD Pipeline

### Jenkins Stages
1. **Build**: Docker image creation
2. **Test**: Unit, integration, and performance tests
3. **Model Validation**: ML model accuracy checks
4. **Security Scan**: Vulnerability assessment
5. **Deploy**: Staging and production deployment
6. **Monitor**: Health checks and alerting

### Automated Triggers
- **Code Push**: Automatic testing and deployment
- **Model Updates**: Retraining and validation
- **Scheduled**: Regular health checks and reports

## 📊 Performance Requirements

### Latency Targets
- **API Response**: <100ms for telemetry ingestion
- **ML Prediction**: <500ms for health prediction
- **Database Queries**: <10ms average
- **Frontend Load**: <2s initial page load

### Throughput Targets
- **Telemetry Ingestion**: >1000 records/second
- **Concurrent Users**: >100 simultaneous users
- **API Requests**: >100 requests/second
- **Model Inference**: >100 predictions/second

## 🔒 Security

### Security Measures
- **Input Validation**: Pydantic models for data validation
- **SQL Injection Prevention**: Parameterized queries
- **CORS Configuration**: Restricted origins
- **Health Checks**: Service availability monitoring
- **Resource Limits**: Memory and CPU constraints

### Best Practices
- **Secrets Management**: Environment variables
- **Network Security**: Internal service communication
- **Container Security**: Minimal base images
- **Regular Updates**: Dependency updates

## 📚 API Documentation

### Core Endpoints
- `GET /health` - System health check
- `POST /api/telemetry` - Submit telemetry data
- `POST /api/predict` - Health prediction
- `GET /api/drives` - List all drives
- `GET /api/drives/{id}` - Drive details
- `GET /api/alerts` - Active alerts
- `GET /api/metrics` - System metrics

### Data Models
- **TelemetryRequest**: SSD telemetry data
- **HealthPredictionResponse**: ML prediction results
- **DriveStatus**: Drive health information
- **Alert**: System alert details

## 🎯 Production Deployment

### Production Checklist
- [ ] Configure production environment variables
- [ ] Set up SSL/TLS certificates
- [ ] Configure load balancer
- [ ] Set up monitoring and alerting
- [ ] Configure backup strategy
- [ ] Set up log aggregation
- [ ] Configure security scanning
- [ ] Set up disaster recovery

### Scaling Considerations
- **Horizontal Scaling**: Multiple backend instances
- **Database Scaling**: Read replicas and connection pooling
- **Cache Scaling**: Redis cluster configuration
- **Load Balancing**: Nginx or cloud load balancer
- **Monitoring**: Distributed tracing and metrics

## 🆘 Troubleshooting

### Common Issues
1. **Database Connection**: Check PostgreSQL status
2. **Redis Connection**: Verify Redis availability
3. **Model Loading**: Ensure model file exists
4. **API Timeouts**: Check service health
5. **Frontend Issues**: Verify API connectivity

### Debug Commands
```bash
# Check service health
make health

# View logs
make logs

# Restart services
docker-compose restart

# Clean and rebuild
make clean && make build
```

## 📞 Support

For issues and questions:
- Check the logs: `make logs`
- Run health checks: `make health`
- Review documentation: `README.md`
- Check GitHub issues for known problems

---

**DriveDoctor** - Production-grade AI-driven SSD diagnostic and testing automation platform 🧠💾

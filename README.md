# DriveDoctor

**AI-Driven SSD Diagnostic and Testing Automation Platform**

DriveDoctor continuously monitors SSD telemetry (IOPS, latency, temperature, wear-leveling, error rates), feeds it through a trained PyTorch CNN, and predicts degradation or early-stage faults. It integrates tightly with Jenkins for automated testing, Docker for containerized environments, and Grafana for real-time visualization.

## Architecture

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

## Quick Start

```bash
# Clone and setup
git clone <repository>
cd DriveDoctor

# Start the full stack
docker-compose up -d

```

## Components

- **AI Diagnostic Engine**: PyTorch CNN for health prediction
- **FastAPI Backend**: REST API with model inference
- **Data Simulation**: fio-based SSD telemetry generation
- **Monitoring**: Grafana + Prometheus visualization
- **CI/CD**: Jenkins automation pipeline
- **Frontend**: React dashboard for diagnostics

## Features

- Real-time SSD telemetry ingestion
- AI-powered failure prediction
- Automated CI/CD testing
- Live performance dashboards
- Containerized deployment
- Comprehensive test suite

## Tech Stack

- **AI/ML**: PyTorch, NumPy, Pandas
- **Backend**: FastAPI, PostgreSQL, Redis
- **Automation**: Jenkins, Docker, GitHub Webhooks
- **Monitoring**: Grafana, Prometheus
- **Simulation**: fio, Python telemetry generator
- **Frontend**: React, TailwindCSS
- **Testing**: pytest, Jenkins CI

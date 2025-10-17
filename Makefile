# DriveDoctor Makefile
# Production-grade AI-driven SSD diagnostic and testing automation platform

.PHONY: help build up down logs clean test lint format install

# Default target
help:
	@echo "DriveDoctor - AI-driven SSD diagnostic platform"
	@echo ""
	@echo "Available commands:"
	@echo "  make build     - Build all Docker images"
	@echo "  make up        - Start all services"
	@echo "  make down      - Stop all services"
	@echo "  make logs      - Show logs from all services"
	@echo "  make clean     - Clean up containers and volumes"
	@echo "  make test      - Run test suite"
	@echo "  make lint      - Run linting"
	@echo "  make format    - Format code"
	@echo "  make install   - Install dependencies"
	@echo "  make dev       - Start development environment"
	@echo "  make prod      - Start production environment"

# Build all images
build:
	@echo "Building DriveDoctor images..."
	docker-compose build

# Start all services
up:
	@echo "Starting DriveDoctor services..."
	docker-compose up -d
	@echo "Services started. Access:"
	@echo "  Frontend: http://localhost:3000"
	@echo "  API: http://localhost:8000"
	@echo "  Grafana: http://localhost:3001"
	@echo "  Jenkins: http://localhost:8080"

# Stop all services
down:
	@echo "Stopping DriveDoctor services..."
	docker-compose down

# Show logs
logs:
	docker-compose logs -f

# Clean up
clean:
	@echo "Cleaning up DriveDoctor..."
	docker-compose down -v
	docker system prune -f
	docker volume prune -f

# Run tests
test:
	@echo "Running DriveDoctor tests..."
	docker-compose -f docker-compose.test.yml up -d postgres redis
	sleep 30
	docker run --rm --network host -v $(PWD):/app -w /app python:3.11-slim bash -c "pip install -r requirements.txt && python -m pytest tests/ -v"
	docker-compose -f docker-compose.test.yml down

# Run linting
lint:
	@echo "Running linting..."
	docker run --rm -v $(PWD):/app -w /app python:3.11-slim bash -c "pip install flake8 black mypy && flake8 backend/ && black --check backend/ && mypy backend/"

# Format code
format:
	@echo "Formatting code..."
	docker run --rm -v $(PWD):/app -w /app python:3.11-slim bash -c "pip install black && black backend/"

# Install dependencies
install:
	@echo "Installing dependencies..."
	pip install -r requirements.txt
	cd frontend && npm install

# Development environment
dev:
	@echo "Starting development environment..."
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d

# Production environment
prod:
	@echo "Starting production environment..."
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Database operations
db-init:
	@echo "Initializing database..."
	docker-compose exec postgres psql -U drivedoctor -d drivedoctor -f /docker-entrypoint-initdb.d/schema.sql

db-reset:
	@echo "Resetting database..."
	docker-compose down postgres
	docker volume rm drivedoctor_postgres_data
	docker-compose up -d postgres
	sleep 30
	make db-init

# Model operations
model-train:
	@echo "🧠 Training DriveDoctor ML model with real data..."
	docker run --rm -v $(PWD):/app -w /app python:3.11-slim bash -c "pip install -r requirements.txt && python scripts/generate_training_data.py"
	docker run --rm -v $(PWD):/app -w /app python:3.11-slim bash -c "pip install -r requirements.txt && python scripts/train_model.py"
	@echo "✅ Model training complete!"

model-predict:
	@echo "Running prediction test..."
	docker-compose exec backend python -c "from backend.models.ssd_health_model import create_model; import numpy as np; model = create_model(); result = model.predict_health(np.random.rand(100, 10).astype(np.float32)); print(f'Prediction: {result}')"

# Full deployment with trained model
deploy-full: model-train build up
	@echo "🚀 DriveDoctor deployed with trained ML model!"

# Deploy to production
deploy-prod:
	@echo "🌐 Deploying DriveDoctor to production..."
	./deploy_to_production.sh

# Monitoring
monitor:
	@echo "Opening monitoring dashboards..."
	@echo "Grafana: http://localhost:3001 (admin/admin)"
	@echo "Prometheus: http://localhost:9090"

# Health check
health:
	@echo "Checking service health..."
	@curl -f http://localhost:8000/health || echo "Backend not responding"
	@curl -f http://localhost:3000 || echo "Frontend not responding"
	@curl -f http://localhost:3001 || echo "Grafana not responding"

# Backup
backup:
	@echo "Creating backup..."
	docker-compose exec postgres pg_dump -U drivedoctor drivedoctor > backup_$(shell date +%Y%m%d_%H%M%S).sql

# Restore
restore:
	@echo "Restoring from backup..."
	@read -p "Enter backup file name: " file; \
	docker-compose exec -T postgres psql -U drivedoctor -d drivedoctor < $$file

# Performance test
perf-test:
	@echo "Running performance tests..."
	docker run --rm --network host -v $(PWD):/app -w /app python:3.11-slim bash -c "pip install -r requirements.txt && python -m pytest tests/performance/ -v --benchmark-only"

# Security scan
security-scan:
	@echo "Running security scan..."
	docker run --rm -v $(PWD):/app securecodewarrior/docker-security-scan:latest /app

# Full CI/CD pipeline
ci:
	@echo "Running full CI/CD pipeline..."
	make lint
	make test
	make build
	make up
	sleep 60
	make health
	make down

# Quick start
quick-start:
	@echo "Quick start DriveDoctor..."
	make build
	make up
	@echo "Waiting for services to start..."
	sleep 60
	make health
	@echo "DriveDoctor is ready!"
	@echo "Access the application at:"
	@echo "  Frontend: http://localhost:3000"
	@echo "  API: http://localhost:8000"
	@echo "  Grafana: http://localhost:3001"
	@echo "  Jenkins: http://localhost:8080"

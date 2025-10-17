pipeline {
    agent any
    
    environment {
        DOCKER_REGISTRY = 'localhost:5000'
        IMAGE_NAME = 'drivedoctor'
        VERSION = "${env.BUILD_NUMBER}"
        DATABASE_URL = 'postgresql://drivedoctor:drivedoctor_pass@postgres:5432/drivedoctor'
        REDIS_URL = 'redis://redis:6379'
    }
    
    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    env.GIT_COMMIT_SHORT = sh(
                        script: "git rev-parse --short HEAD",
                        returnStdout: true
                    ).trim()
                }
            }
        }
        
        stage('Build Backend') {
            steps {
                script {
                    echo "Building DriveDoctor Backend..."
                    sh """
                        docker build -f Dockerfile.backend -t ${IMAGE_NAME}-backend:${VERSION} .
                        docker tag ${IMAGE_NAME}-backend:${VERSION} ${IMAGE_NAME}-backend:latest
                    """
                }
            }
        }
        
        stage('Build Frontend') {
            steps {
                script {
                    echo "Building DriveDoctor Frontend..."
                    sh """
                        cd frontend
                        docker build -t ${IMAGE_NAME}-frontend:${VERSION} .
                        docker tag ${IMAGE_NAME}-frontend:${VERSION} ${IMAGE_NAME}-frontend:latest
                    """
                }
            }
        }
        
        stage('Build Simulator') {
            steps {
                script {
                    echo "Building DriveDoctor Simulator..."
                    sh """
                        docker build -f Dockerfile.simulator -t ${IMAGE_NAME}-simulator:${VERSION} .
                        docker tag ${IMAGE_NAME}-simulator:${VERSION} ${IMAGE_NAME}-simulator:latest
                    """
                }
            }
        }
        
        stage('Unit Tests') {
            steps {
                script {
                    echo "Running unit tests..."
                    sh """
                        docker run --rm -v \$(pwd):/app -w /app python:3.11-slim bash -c "
                            pip install -r requirements.txt &&
                            python -m pytest tests/unit/ -v --cov=backend --cov-report=xml
                        "
                    """
                }
            }
            post {
                always {
                    publishCoverage adapters: [
                        coberturaAdapter('coverage.xml')
                    ], sourceFileResolver: sourceFiles('STORE_LAST_BUILD')
                }
            }
        }
        
        stage('Integration Tests') {
            steps {
                script {
                    echo "Starting test environment..."
                    sh """
                        docker-compose -f docker-compose.test.yml up -d postgres redis
                        sleep 30
                    """
                    
                    echo "Running integration tests..."
                    sh """
                        docker run --rm --network host -v \$(pwd):/app -w /app python:3.11-slim bash -c "
                            pip install -r requirements.txt &&
                            python -m pytest tests/integration/ -v
                        "
                    """
                }
            }
            post {
                always {
                    sh "docker-compose -f docker-compose.test.yml down"
                }
            }
        }
        
        stage('Model Validation') {
            steps {
                script {
                    echo "Validating ML model..."
                    sh """
                        docker run --rm -v \$(pwd):/app -w /app python:3.11-slim bash -c "
                            pip install -r requirements.txt &&
                            python -c '
                                from backend.models.ssd_health_model import create_model, SSDTelemetry
                                import numpy as np
                                
                                # Create test model
                                model = create_model()
                                
                                # Generate test data
                                test_data = np.random.rand(100, 10).astype(np.float32)
                                
                                # Test prediction
                                prediction = model.predict_health(test_data)
                                print(f\"Model validation successful: {prediction}\")
                            '
                        "
                    """
                }
            }
        }
        
        stage('API Tests') {
            steps {
                script {
                    echo "Starting API test environment..."
                    sh """
                        docker-compose -f docker-compose.test.yml up -d
                        sleep 60
                    """
                    
                    echo "Running API tests..."
                    sh """
                        docker run --rm --network host -v \$(pwd):/app -w /app python:3.11-slim bash -c "
                            pip install -r requirements.txt &&
                            python -m pytest tests/api/ -v
                        "
                    """
                }
            }
            post {
                always {
                    sh "docker-compose -f docker-compose.test.yml down"
                }
            }
        }
        
        stage('Performance Tests') {
            steps {
                script {
                    echo "Running performance tests..."
                    sh """
                        docker run --rm --network host -v \$(pwd):/app -w /app python:3.11-slim bash -c "
                            pip install -r requirements.txt &&
                            python -m pytest tests/performance/ -v --benchmark-only
                        "
                    """
                }
            }
        }
        
        stage('Security Scan') {
            steps {
                script {
                    echo "Running security scan..."
                    sh """
                        docker run --rm -v \$(pwd):/app securecodewarrior/docker-security-scan:latest /app
                    """
                }
            }
        }
        
        stage('Deploy to Staging') {
            when {
                branch 'develop'
            }
            steps {
                script {
                    echo "Deploying to staging environment..."
                    sh """
                        docker-compose -f docker-compose.staging.yml up -d
                        sleep 30
                        
                        # Health check
                        curl -f http://localhost:8000/health || exit 1
                        curl -f http://localhost:3000 || exit 1
                    """
                }
            }
        }
        
        stage('Deploy to Production') {
            when {
                branch 'main'
            }
            steps {
                script {
                    echo "Deploying to production environment..."
                    sh """
                        docker-compose up -d
                        sleep 30
                        
                        # Health check
                        curl -f http://localhost:8000/health || exit 1
                        curl -f http://localhost:3000 || exit 1
                    """
                }
            }
        }
        
        stage('Model Retraining') {
            when {
                anyOf {
                    branch 'main'
                    triggeredBy 'TimerTrigger'
                }
            }
            steps {
                script {
                    echo "Triggering model retraining..."
                    sh """
                        curl -X POST http://localhost:8000/api/models/retrain \\
                            -H "Content-Type: application/json" \\
                            -d '{"training_data_path": "/app/data/training_data.csv"}'
                    """
                }
            }
        }
    }
    
    post {
        always {
            echo "Pipeline completed"
            cleanWs()
        }
        success {
            echo "Pipeline succeeded"
            // Send success notification
        }
        failure {
            echo "Pipeline failed"
            // Send failure notification
        }
        unstable {
            echo "Pipeline unstable"
            // Send unstable notification
        }
    }
}

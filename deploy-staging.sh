#!/bin/bash

# Deploy AI Learning Agent - Development/Staging Environment
# Uses AWS Secrets Manager for configuration

set -e

# Add Rancher Desktop Docker to PATH
export PATH="/Applications/Rancher Desktop.app/Contents/Resources/resources/darwin/bin:$PATH"

# Set Docker context to Rancher Desktop
docker context use rancher-desktop

echo "🔧 Deploying AI Learning Agent - Development Environment"
echo "=================================================="

# Check AWS credentials
echo "🔍 Checking AWS credentials..."
if ! aws sts get-caller-identity &> /dev/null; then
    echo "❌ AWS credentials not configured!"
    echo "💡 Configure AWS credentials using 'aws configure' or environment variables"
    exit 1
fi

# Verify Secrets Manager access
echo "🔐 Verifying access to AWS Secrets Manager..."
if ! aws secretsmanager get-secret-value --secret-id "ai-learning-agent/dev/config" &> /dev/null; then
    echo "❌ Cannot access development secrets in AWS Secrets Manager!"
    echo "💡 Ensure the secret 'ai-learning-agent/dev/config' exists and you have permission to access it"
    exit 1
fi

echo "✅ AWS access verified"

# Set environment variables for staging deployment
export ENVIRONMENT=development
export AWS_REGION=${AWS_REGION:-us-east-1}
export COMPOSE_FILE=docker-compose.staging.yml

# Get AWS credentials for containers
export AWS_ACCESS_KEY_ID=$(aws configure get aws_access_key_id)
export AWS_SECRET_ACCESS_KEY=$(aws configure get aws_secret_access_key)

if [ -z "$AWS_ACCESS_KEY_ID" ] || [ -z "$AWS_SECRET_ACCESS_KEY" ]; then
    echo "❌ AWS credentials not found in AWS CLI configuration!"
    echo "💡 Run 'aws configure' to set up your credentials"
    exit 1
fi

echo "🧹 Cleaning up previous containers..."
docker compose -f docker-compose.staging.yml down --remove-orphans

echo "🏗️  Building containers..."
docker compose -f docker-compose.staging.yml build

echo "🚀 Starting services..."
docker compose -f docker-compose.staging.yml up -d

echo "⏳ Waiting for services to be ready..."
sleep 15

# Health checks
echo "🔍 Checking service health..."
if curl -f http://localhost:8000/health &> /dev/null; then
    echo "✅ Backend is healthy"
else
    echo "❌ Backend health check failed"
    echo "🔍 Check logs: docker compose -f docker-compose.staging.yml logs backend"
fi

if curl -f http://localhost:3000 &> /dev/null; then
    echo "✅ Frontend is accessible"
else
    echo "❌ Frontend health check failed"
    echo "🔍 Check logs: docker compose -f docker-compose.staging.yml logs frontend"
fi

echo ""
echo "🎉 Development deployment complete!"
echo "🔐 Configuration loaded from AWS Secrets Manager: ai-learning-agent/dev/config"
echo "🌐 Frontend: http://localhost:3000"
echo "🔧 Backend API: http://localhost:8000"
echo "📚 API Docs: http://localhost:8000/docs"
echo "💾 Database: localhost:5432"
echo ""
echo "🔍 View logs: docker compose -f docker-compose.staging.yml logs -f"
echo "🛑 Stop services: docker compose -f docker-compose.staging.yml down"
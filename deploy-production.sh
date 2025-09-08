#!/bin/bash

# Deploy AI Learning Agent - Production Environment
# Uses AWS Secrets Manager for configuration

set -e

echo "🚀 Deploying AI Learning Agent - Production Environment"
echo "=================================================="

# Production deployment confirmation
echo "⚠️  This will deploy to PRODUCTION environment!"
echo "🔐 Configuration will be loaded from AWS Secrets Manager: ai-learning-agent/prod/config"
echo ""
read -p "Are you sure you want to continue? (yes/no): " confirm

if [ "$confirm" != "yes" ]; then
    echo "❌ Deployment cancelled"
    exit 1
fi

# Check AWS credentials
echo "🔍 Checking AWS credentials..."
if ! aws sts get-caller-identity &> /dev/null; then
    echo "❌ AWS credentials not configured!"
    echo "💡 Configure AWS credentials using 'aws configure' or environment variables"
    exit 1
fi

# Verify Secrets Manager access
echo "🔐 Verifying access to production secrets..."
if ! aws secretsmanager get-secret-value --secret-id "ai-learning-agent/prod/config" &> /dev/null; then
    echo "❌ Cannot access production secrets in AWS Secrets Manager!"
    echo "💡 Ensure the secret 'ai-learning-agent/prod/config' exists and you have permission to access it"
    exit 1
fi

echo "✅ Production secrets access verified"

# Set environment variables for production deployment
export ENVIRONMENT=production
export AWS_REGION=${AWS_REGION:-us-east-1}
export COMPOSE_FILE=docker-compose.production.yml

# Get AWS credentials for containers
export AWS_ACCESS_KEY_ID=$(aws configure get aws_access_key_id)
export AWS_SECRET_ACCESS_KEY=$(aws configure get aws_secret_access_key)

if [ -z "$AWS_ACCESS_KEY_ID" ] || [ -z "$AWS_SECRET_ACCESS_KEY" ]; then
    echo "❌ AWS credentials not found in AWS CLI configuration!"
    exit 1
fi

# Generate secure database password for production
export POSTGRES_PASSWORD=$(openssl rand -base64 32)
echo "🔐 Generated secure database password"

echo "🧹 Cleaning up previous containers..."
docker-compose -f docker-compose.production.yml down --remove-orphans

echo "🏗️  Building containers..."
docker-compose -f docker-compose.production.yml build --no-cache

echo "🚀 Starting production services..."
docker-compose -f docker-compose.production.yml up -d

echo "⏳ Waiting for services to be ready..."
sleep 20

# Health checks
echo "🔍 Checking service health..."
if curl -f http://localhost:8000/health &> /dev/null; then
    echo "✅ Backend is healthy"
else
    echo "❌ Backend health check failed"
    echo "🔍 Check logs: docker-compose -f docker-compose.production.yml logs backend"
    exit 1
fi

if curl -f http://localhost &> /dev/null; then
    echo "✅ Frontend is accessible"
else
    echo "❌ Frontend health check failed"
    echo "🔍 Check logs: docker-compose -f docker-compose.production.yml logs frontend"
    exit 1
fi

echo ""
echo "🎉 PRODUCTION DEPLOYMENT SUCCESSFUL!"
echo "=================================================="
echo "🔐 Configuration loaded from AWS Secrets Manager: ai-learning-agent/prod/config"
echo "🌐 Application: http://localhost (port 80)"
echo "🔒 HTTPS: https://localhost (port 443)"
echo "🔧 Backend API: http://localhost:8000"
echo "📚 API Docs: http://localhost:8000/docs"
echo ""
echo "🔍 Monitor logs: docker-compose -f docker-compose.production.yml logs -f"
echo "📊 View status: docker-compose -f docker-compose.production.yml ps"
echo "🛑 Emergency stop: docker-compose -f docker-compose.production.yml down"
echo ""
echo "⚠️  Important: Configure your domain DNS to point to this server"
echo "🔒 Important: Set up SSL certificates for HTTPS in production"
echo ""
echo "📋 Database password (SAVE THIS): $POSTGRES_PASSWORD"
#!/bin/bash

# Deploy AI Learning Agent - Local Development Environment
# Uses .env file for configuration

set -e

echo "🏠 Deploying AI Learning Agent - Local Development Environment"
echo "=================================================="

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "❌ .env file not found!"
    echo "💡 Copy .env.local to .env and configure your local settings"
    cp .env.local .env
    echo "✅ Created .env file from template"
fi

# Validate environment configuration
echo "🔍 Validating environment configuration..."
if command -v python3 &> /dev/null; then
    python3 env_validator.py
else
    echo "⚠️  Python3 not found, skipping validation"
fi

# Set environment for local development
export ENVIRONMENT=local
export COMPOSE_FILE=docker-compose.dev.yml

echo "🧹 Cleaning up previous containers..."
docker-compose -f docker-compose.dev.yml down --remove-orphans

echo "🏗️  Building containers..."
docker-compose -f docker-compose.dev.yml build

echo "🚀 Starting services..."
docker-compose -f docker-compose.dev.yml up -d

echo "⏳ Waiting for services to be ready..."
sleep 10

# Health checks
echo "🔍 Checking service health..."
if curl -f http://localhost:8000/health &> /dev/null; then
    echo "✅ Backend is healthy"
else
    echo "❌ Backend health check failed"
fi

if curl -f http://localhost:3000 &> /dev/null; then
    echo "✅ Frontend is accessible"
else
    echo "❌ Frontend health check failed"
fi

echo ""
echo "🎉 Local deployment complete!"
echo "🌐 Frontend: http://localhost:3000"
echo "🔧 Backend API: http://localhost:8000"
echo "📚 API Docs: http://localhost:8000/docs"
echo "💾 Database: localhost:5432"
echo ""
echo "🔍 View logs: docker-compose -f docker-compose.dev.yml logs -f"
echo "🛑 Stop services: docker-compose -f docker-compose.dev.yml down"
echo ""
echo "📋 Default admin credentials will be shown in backend logs"
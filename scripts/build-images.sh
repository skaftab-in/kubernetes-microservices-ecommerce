#!/bin/bash

# Build Docker images for all microservices
# This script builds images for Minikube's Docker daemon

set -e

echo "🐳 Building Docker images for microservices..."
echo "=============================================="

# Use Minikube's Docker daemon
eval $(minikube docker-env)

# Build User Service
echo "📦 Building User Service..."
cd services/user-service
docker build -t user-service:latest .
cd ../..

# Build Product Service
echo "📦 Building Product Service..."
cd services/product-service
docker build -t product-service:latest .
cd ../..

# Build Order Service
echo "📦 Building Order Service..."
cd services/order-service
docker build -t order-service:latest .
cd ../..

# Build Notification Service
echo "📦 Building Notification Service..."
cd services/notification-service
docker build -t notification-service:latest .
cd ../..

echo ""
echo "✅ All images built successfully!"
echo ""
echo "📋 Built images:"
docker images | grep -E "user-service|product-service|order-service|notification-service"

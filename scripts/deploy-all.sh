#!/bin/bash

# Deploy all Kubernetes resources in the correct order
# This script deploys the entire microservices application to Minikube

set -e

echo "🚀 Deploying Microservices Application to Kubernetes"
echo "====================================================="

# Check if Minikube is running
if ! minikube status &> /dev/null; then
    echo "❌ Minikube is not running. Please start Minikube first:"
    echo "   minikube start --cpus=4 --memory=8192"
    exit 1
fi

# Enable required addons
echo "🔧 Enabling Minikube addons..."
minikube addons enable ingress
minikube addons enable metrics-server

# Create namespaces
echo ""
echo "📁 Creating namespaces..."
kubectl apply -f k8s/namespaces/namespaces.yaml

# Wait for namespaces to be ready
sleep 2

# Create secrets
echo ""
echo "🔐 Creating secrets..."
kubectl apply -f k8s/secrets.yaml

# Deploy databases
echo ""
echo "💾 Deploying PostgreSQL databases..."
kubectl apply -f k8s/databases/postgres-user.yaml
kubectl apply -f k8s/databases/postgres-product.yaml
kubectl apply -f k8s/databases/postgres-order.yaml
kubectl apply -f k8s/databases/postgres-notification.yaml

echo "⏳ Waiting for databases to be ready..."
kubectl wait --for=condition=ready pod -l app=postgres-user -n database --timeout=120s
kubectl wait --for=condition=ready pod -l app=postgres-product -n database --timeout=120s
kubectl wait --for=condition=ready pod -l app=postgres-order -n database --timeout=120s
kubectl wait --for=condition=ready pod -l app=postgres-notification -n database --timeout=120s

# Deploy RabbitMQ
echo ""
echo "🐰 Deploying RabbitMQ..."
kubectl apply -f k8s/messaging/rabbitmq.yaml

echo "⏳ Waiting for RabbitMQ to be ready..."
kubectl wait --for=condition=ready pod -l app=rabbitmq -n messaging --timeout=120s

# Deploy microservices
echo ""
echo "🎯 Deploying microservices..."
kubectl apply -f k8s/services/user-service.yaml
kubectl apply -f k8s/services/product-service.yaml
kubectl apply -f k8s/services/order-service.yaml
kubectl apply -f k8s/services/notification-service.yaml

echo "⏳ Waiting for services to be ready..."
kubectl wait --for=condition=ready pod -l app=user-service -n backend --timeout=120s
kubectl wait --for=condition=ready pod -l app=product-service -n backend --timeout=120s
kubectl wait --for=condition=ready pod -l app=order-service -n backend --timeout=120s
kubectl wait --for=condition=ready pod -l app=notification-service -n backend --timeout=120s

# Deploy Ingress
echo ""
echo "🌐 Deploying Ingress..."
kubectl apply -f k8s/ingress/ingress.yaml

# Deploy monitoring
echo ""
echo "📊 Deploying monitoring stack..."
kubectl apply -f k8s/monitoring/prometheus.yaml
kubectl apply -f k8s/monitoring/grafana.yaml

echo "⏳ Waiting for monitoring to be ready..."
kubectl wait --for=condition=ready pod -l app=prometheus -n monitoring --timeout=120s
kubectl wait --for=condition=ready pod -l app=grafana -n monitoring --timeout=120s

echo ""
echo "✅ Deployment complete!"
echo ""
echo "📋 Deployment Summary:"
echo "====================="
echo ""
echo "Namespaces:"
kubectl get namespaces | grep -E "backend|database|messaging|monitoring"
echo ""
echo "Pods:"
kubectl get pods --all-namespaces | grep -E "backend|database|messaging|monitoring"
echo ""
echo "Services:"
kubectl get services --all-namespaces | grep -E "backend|database|messaging|monitoring"
echo ""
echo "🔗 Access URLs:"
echo "=============="
MINIKUBE_IP=$(minikube ip)
echo "Ingress (API Gateway):     http://$MINIKUBE_IP (add 'microservices.local' to /etc/hosts)"
echo "RabbitMQ Management:       http://$MINIKUBE_IP:30672 (user: admin, pass: rabbitmq_password_123)"
echo "Prometheus:                http://$MINIKUBE_IP:30090"
echo "Grafana:                   http://$MINIKUBE_IP:30300 (user: admin, pass: admin123)"
echo ""
echo "💡 To add host entry, run:"
echo "   echo \"$MINIKUBE_IP microservices.local\" | sudo tee -a /etc/hosts"

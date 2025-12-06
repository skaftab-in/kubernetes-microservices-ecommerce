#!/bin/bash

# Cleanup all Kubernetes resources

set -e

echo "🧹 Cleaning up Kubernetes resources..."
echo "======================================"

# Delete all resources in reverse order
echo "Deleting monitoring..."
kubectl delete -f k8s/monitoring/grafana.yaml --ignore-not-found=true
kubectl delete -f k8s/monitoring/prometheus.yaml --ignore-not-found=true

echo "Deleting ingress..."
kubectl delete -f k8s/ingress/ingress.yaml --ignore-not-found=true

echo "Deleting microservices..."
kubectl delete -f k8s/services/notification-service.yaml --ignore-not-found=true
kubectl delete -f k8s/services/order-service.yaml --ignore-not-found=true
kubectl delete -f k8s/services/product-service.yaml --ignore-not-found=true
kubectl delete -f k8s/services/user-service.yaml --ignore-not-found=true

echo "Deleting RabbitMQ..."
kubectl delete -f k8s/messaging/rabbitmq.yaml --ignore-not-found=true

echo "Deleting databases..."
kubectl delete -f k8s/databases/postgres-notification.yaml --ignore-not-found=true
kubectl delete -f k8s/databases/postgres-order.yaml --ignore-not-found=true
kubectl delete -f k8s/databases/postgres-product.yaml --ignore-not-found=true
kubectl delete -f k8s/databases/postgres-user.yaml --ignore-not-found=true

echo "Deleting secrets..."
kubectl delete -f k8s/secrets.yaml --ignore-not-found=true

echo "Deleting namespaces..."
kubectl delete -f k8s/namespaces/namespaces.yaml --ignore-not-found=true

echo ""
echo "✅ Cleanup complete!"

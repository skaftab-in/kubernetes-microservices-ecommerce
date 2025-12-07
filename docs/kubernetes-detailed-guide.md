# Kubernetes Detailed Deployment Guide

This document provides a comprehensive, step-by-step guide for deploying the microservices application to Kubernetes. It focuses on manual commands and detailed explanations of the configuration files, replacing the reliance on automated scripts for educational purposes.

## Prerequisites

Ensure the following tools are installed and configured:
- **Minikube**: For running a local Kubernetes cluster.
- **kubectl**: The Kubernetes command-line tool.
- **Docker**: For building container images.

## 1. Environment Setup

Start your Minikube cluster with sufficient resources.

```bash
minikube start --cpus=4 --memory=8192 --disk-size=20g
```

Enable the necessary addons for Ingress (routing) and Metrics (monitoring).

```bash
minikube addons enable ingress
minikube addons enable metrics-server
```

Configure your shell to use Minikube's Docker daemon. This allows Minikube to access images you build locally without pushing them to a registry.

```bash
eval $(minikube docker-env)
```

## 2. Container Image Creation

You must build a Docker image for each microservice. Run these commands from the root of the project directory.

### User Service

```bash
docker build -t user-service:latest -f services/user-service/Dockerfile services/user-service
```

### Product Service

```bash
docker build -t product-service:latest -f services/product-service/Dockerfile services/product-service
```

### Order Service

```bash
docker build -t order-service:latest -f services/order-service/Dockerfile services/order-service
```

### Notification Service

```bash
docker build -t notification-service:latest -f services/notification-service/Dockerfile services/notification-service
```

### Frontend Application

```bash
docker build -t frontend:latest -f frontend/Dockerfile frontend
```

## 3. Kubernetes Deployment

Deploy the application components in the following order to ensure dependencies are met.

### Step 3.1: Namespaces

Create logical isolation for your resources.

```bash
kubectl apply -f k8s/namespaces.yaml
```

**Explanation**: This creates namespaces like `backend`, `database`, `messaging`, and `monitoring`. Namespaces allow you to group related resources and manage access control and resource quotas.

### Step 3.2: Secrets

Create sensitive data storage (passwords, keys).

```bash
kubectl apply -f k8s/secrets.yaml
```

**Explanation**: Secrets store sensitive information like database passwords and API keys. They are base64 encoded and mounted into pods as environment variables or files, keeping them separate from the application code.

### Step 3.3: Databases

Deploy the PostgreSQL instances.

```bash
kubectl apply -f k8s/database/
```

**Explanation**: This applies all files in the `k8s/database/` directory. Each service (User, Product, Order, Notification) has its own `StatefulSet` and `Service`.
- **StatefulSet**: Manages the deployment and scaling of a set of Pods, and provides guarantees about the ordering and uniqueness of these Pods. Crucial for databases to maintain persistent identity.
- **PersistentVolumeClaim (PVC)**: Requests storage resources. Ensures data survives even if the Pod is restarted.

Wait for databases to be ready:
```bash
kubectl rollout status statefulset/postgres-user -n database
kubectl rollout status statefulset/postgres-product -n database
kubectl rollout status statefulset/postgres-order -n database
kubectl rollout status statefulset/postgres-notification -n database
```

### Step 3.4: Messaging (RabbitMQ)

Deploy the message broker.

```bash
kubectl apply -f k8s/messaging/rabbitmq.yaml
```

**Explanation**: Deploys RabbitMQ as a StatefulSet. It facilitates asynchronous communication between the Order Service and Notification Service.

### Step 3.5: Backend Microservices

Deploy the application logic.

```bash
kubectl apply -f k8s/backend/user-service.yaml
kubectl apply -f k8s/backend/product-service.yaml
kubectl apply -f k8s/backend/order-service.yaml
kubectl apply -f k8s/backend/notification-service.yaml
```

**Explanation**: Each file contains a `Deployment` and a `Service`.
- **Deployment**: Defines the desired state for your application (e.g., 3 replicas of the User Service). It manages the creation and updating of ReplicaSets.
- **Service**: Exposes the application running on a set of Pods as a network service. It provides a stable IP address and DNS name (e.g., `user-service.backend.svc.cluster.local`).

### Step 3.6: Frontend

Deploy the web interface.

```bash
kubectl apply -f k8s/frontend/frontend.yaml
```

### Step 3.7: Ingress (Routing)

Configure external access.

```bash
kubectl apply -f k8s/ingress.yaml
```

**Explanation**: The Ingress resource manages external access to the services in a cluster, typically HTTP. It provides load balancing, SSL termination, and name-based virtual hosting. It routes traffic from `microservices.local` to the appropriate backend service based on the path (e.g., `/api/users` -> User Service).

### Step 3.8: Monitoring

Deploy Prometheus and Grafana.

```bash
kubectl apply -f k8s/monitoring/
```

## 4. Verification

Check the status of all pods to ensure everything is running correctly.

```bash
kubectl get pods --all-namespaces
```

You should see all pods in the `Running` state.

## 5. Accessing the Application

Add the Minikube IP to your hosts file to access the application via the configured domain.

```bash
echo "$(minikube ip) microservices.local" | sudo tee -a /etc/hosts
```

You can now access the application at `http://microservices.local`.

## Configuration File Breakdown

### Deployment (e.g., `user-service.yaml`)
- **replicas**: Number of identical pods to run (High Availability).
- **selector**: How the deployment finds which pods to manage.
- **template**: The blueprint for the pod (container image, ports, env vars).
- **livenessProbe**: Checks if the application is alive. If it fails, Kubernetes restarts the pod.
- **readinessProbe**: Checks if the application is ready to serve traffic. If it fails, the pod is removed from the service load balancer.

### Service (e.g., `user-service.yaml`)
- **type**: `ClusterIP` (default) exposes the service on a cluster-internal IP. `NodePort` exposes it on each node's IP. `LoadBalancer` exposes it externally using a cloud provider's load balancer.
- **ports**: Maps the incoming port to the target port on the container.

### ConfigMap
Stores non-confidential data in key-value pairs. Used for configuration files or environment variables.

### Secret
Similar to ConfigMap but intended for sensitive data.

### Ingress
Collection of rules that allow inbound connections to reach the cluster services.

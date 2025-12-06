# Production-Ready Microservices Application

A comprehensive microservices-based application demonstrating modern DevOps practices, cloud-native architecture, and Kubernetes deployment patterns.

## 🎯 Project Overview

This project implements a complete e-commerce-style microservices architecture with 4 independent services, each with its own database, deployed on Kubernetes (Minikube). It's designed as a learning platform for DevOps engineers to understand:

- Microservices architecture patterns
- Container orchestration with Kubernetes
- Service-to-service communication (HTTP + async messaging)
- Database per service pattern
- JWT-based authentication
- Monitoring and observability
- Production-ready deployment practices

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Ingress (Nginx)                       │
└────────────┬─────────────┬──────────────┬───────────────────┘
             │             │              │
    ┌────────▼────┐  ┌────▼──────┐  ┌───▼────────┐
    │    User     │  │  Product  │  │   Order    │
    │   Service   │  │  Service  │  │  Service   │
    │   (8000)    │  │   (8001)  │  │   (8002)   │
    └──────┬──────┘  └─────┬─────┘  └──────┬─────┘
           │               │                │
           │               │                │ Publishes
           │               │                ▼
    ┌──────▼──────┐ ┌─────▼─────┐   ┌─────────────┐
    │ PostgreSQL  │ │PostgreSQL │   │  RabbitMQ   │
    │   (userdb)  │ │(productdb)│   │   Queue     │
    └─────────────┘ └───────────┘   └──────┬──────┘
                                            │ Consumes
                                     ┌──────▼──────────┐
                                     │  Notification   │
                                     │    Service      │
                                     └────────┬────────┘
                                              │
                                       ┌──────▼──────┐
                                       │ PostgreSQL  │
                                       │(notifydb)   │
                                       └─────────────┘
```

## 🚀 Services

### 1. User Service (Port 8000)
- User registration and authentication
- JWT token generation
- Profile management
- **Database**: PostgreSQL (userdb)

### 2. Product Service (Port 8001)
- Product CRUD operations
- Category-based filtering
- Pagination support
- Admin-only write operations
- **Database**: PostgreSQL (productdb)

### 3. Order Service (Port 8002)
- Order placement
- Product availability validation
- Inter-service communication with Product Service
- Async notification via RabbitMQ
- **Database**: PostgreSQL (orderdb)

### 4. Notification Service
- Consumes order events from RabbitMQ
- Sends email notifications (console logging in demo mode)
- Notification logging
- **Database**: PostgreSQL (notificationdb)

## 🛠️ Technology Stack

- **Backend**: Python Flask
- **Database**: PostgreSQL (separate instance per service)
- **Message Queue**: RabbitMQ
- **Authentication**: JWT
- **Container Runtime**: Docker
- **Orchestration**: Kubernetes (Minikube)
- **Monitoring**: Prometheus + Grafana
- **Ingress**: Nginx Ingress Controller

## 📋 Prerequisites

- **Minikube**: v1.30+
- **kubectl**: v1.27+
- **Docker**: v20.10+
- **System Requirements**:
  - 4 CPU cores
  - 8GB RAM
  - 20GB disk space

## 🚀 Quick Start

### 1. Start Minikube

```bash
minikube start --cpus=4 --memory=8192
```

### 2. Build Docker Images

```bash
./scripts/build-images.sh
```

### 3. Deploy to Kubernetes

```bash
./scripts/deploy-all.sh
```

### 4. Add Host Entry

```bash
echo "$(minikube ip) microservices.local" | sudo tee -a /etc/hosts
```

### 5. Initialize Sample Data

```bash
./scripts/init-data.sh
```

## 🔗 Access URLs

After deployment, access the services at:

- **API Gateway**: http://microservices.local
- **RabbitMQ Management**: http://$(minikube ip):30672
  - Username: `admin`
  - Password: `rabbitmq_password_123`
- **Prometheus**: http://$(minikube ip):30090
- **Grafana**: http://$(minikube ip):30300
  - Username: `admin`
  - Password: `admin123`

## 📚 Documentation

- [Architecture Documentation](docs/architecture.md) - Detailed system design
- [API Documentation](docs/api-documentation.md) - Complete API reference
- [Deployment Guide](docs/deployment-guide.md) - Step-by-step deployment instructions

## 🧪 Testing

### Run Unit Tests

```bash
# User Service
cd services/user-service
python -m pytest tests/

# Product Service
cd services/product-service
python -m pytest tests/

# Order Service
cd services/order-service
python -m pytest tests/

# Notification Service
cd services/notification-service
python -m pytest tests/
```

### API Testing with Postman

Import the Postman collection from `tests/postman/microservices-collection.json` and run the test suite.

## 📊 Monitoring

### Prometheus Metrics

All services export Prometheus metrics at `/metrics` endpoint. Access Prometheus at http://$(minikube ip):30090 to query metrics.

### Grafana Dashboards

Access Grafana at http://$(minikube ip):30300 to visualize:
- Request rates
- Response times
- Error rates
- Resource utilization

## 🔄 Scaling Services

Scale any service horizontally:

```bash
kubectl scale deployment user-service -n backend --replicas=5
kubectl scale deployment product-service -n backend --replicas=5
kubectl scale deployment order-service -n backend --replicas=5
```

## 🔄 Rolling Updates

Update a service with zero downtime:

```bash
# Build new image
cd services/user-service
docker build -t user-service:v2 .

# Update deployment
kubectl set image deployment/user-service user-service=user-service:v2 -n backend

# Monitor rollout
kubectl rollout status deployment/user-service -n backend
```

## 🧹 Cleanup

Remove all resources:

```bash
./scripts/cleanup.sh
```

Stop Minikube:

```bash
minikube stop
```

## 📁 Project Structure

```
micro-service/
├── services/
│   ├── user-service/
│   ├── product-service/
│   ├── order-service/
│   └── notification-service/
├── k8s/
│   ├── namespaces/
│   ├── databases/
│   ├── messaging/
│   ├── services/
│   ├── monitoring/
│   └── ingress/
├── docs/
├── tests/
├── scripts/
└── README.md
```

## 🎓 Learning Objectives

This project demonstrates:

✅ Microservices architecture with independent services  
✅ Database per service pattern  
✅ JWT-based authentication and authorization  
✅ Synchronous communication (HTTP/REST)  
✅ Asynchronous communication (RabbitMQ)  
✅ Docker multi-stage builds  
✅ Kubernetes deployments, services, and ingress  
✅ StatefulSets for databases  
✅ ConfigMaps and Secrets management  
✅ Persistent volumes for data  
✅ Health checks and readiness probes  
✅ Horizontal pod autoscaling  
✅ Rolling updates and rollbacks  
✅ Monitoring with Prometheus and Grafana  

## 🤝 Contributing

This is a learning project. Feel free to fork, modify, and experiment!

## 📝 License

MIT License - feel free to use this project for learning and development.

## 🙏 Acknowledgments

Built as a comprehensive DevOps learning platform for Kubernetes and microservices architecture.

# System Architecture Documentation

## Overview

This document provides a comprehensive overview of the microservices architecture, design decisions, and implementation details.

## Architecture Diagram

```mermaid
graph TB
    subgraph "External Access"
        Client[Client/Browser]
    end
    
    subgraph "Ingress Layer"
        Ingress[Nginx Ingress Controller]
    end
    
    subgraph "Backend Namespace"
        US[User Service<br/>Port 8000]
        PS[Product Service<br/>Port 8001]
        OS[Order Service<br/>Port 8002]
        NS[Notification Service]
    end
    
    subgraph "Database Namespace"
        DB1[(PostgreSQL<br/>userdb)]
        DB2[(PostgreSQL<br/>productdb)]
        DB3[(PostgreSQL<br/>orderdb)]
        DB4[(PostgreSQL<br/>notificationdb)]
    end
    
    subgraph "Messaging Namespace"
        RMQ[RabbitMQ<br/>Queue]
    end
    
    subgraph "Monitoring Namespace"
        PROM[Prometheus]
        GRAF[Grafana]
    end
    
    Client -->|HTTP| Ingress
    Ingress -->|/api/users/*| US
    Ingress -->|/api/products/*| PS
    Ingress -->|/api/orders/*| OS
    
    US --> DB1
    PS --> DB2
    OS --> DB3
    NS --> DB4
    
    OS -->|HTTP| PS
    OS -->|Publish| RMQ
    RMQ -->|Consume| NS
    
    US -.->|Metrics| PROM
    PS -.->|Metrics| PROM
    OS -.->|Metrics| PROM
    PROM --> GRAF
```

## Service Communication Flow

```mermaid
sequenceDiagram
    participant Client
    participant Ingress
    participant UserService
    participant ProductService
    participant OrderService
    participant RabbitMQ
    participant NotificationService
    
    Client->>Ingress: POST /api/users/signup
    Ingress->>UserService: Create User
    UserService-->>Client: User Created + JWT
    
    Client->>Ingress: POST /api/users/login
    Ingress->>UserService: Authenticate
    UserService-->>Client: JWT Token
    
    Client->>Ingress: POST /api/orders (with JWT)
    Ingress->>OrderService: Create Order
    OrderService->>ProductService: Validate Products
    ProductService-->>OrderService: Product Details
    OrderService->>RabbitMQ: Publish Order Event
    OrderService-->>Client: Order Confirmed
    
    RabbitMQ->>NotificationService: Order Event
    NotificationService->>NotificationService: Send Email
    NotificationService->>NotificationService: Log Notification
```

## Database Schema

### User Service Database (userdb)

```sql
CREATE TABLE users (
    id VARCHAR(36) PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_email ON users(email);
```

### Product Service Database (productdb)

```sql
CREATE TABLE products (
    id VARCHAR(36) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    price NUMERIC(10, 2) NOT NULL,
    stock_quantity INTEGER NOT NULL DEFAULT 0,
    category VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_products_name ON products(name);
CREATE INDEX idx_products_category ON products(category);
```

### Order Service Database (orderdb)

```sql
CREATE TABLE orders (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL,
    total_amount NUMERIC(10, 2) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE order_items (
    id VARCHAR(36) PRIMARY KEY,
    order_id VARCHAR(36) NOT NULL REFERENCES orders(id),
    product_id VARCHAR(36) NOT NULL,
    product_name VARCHAR(255) NOT NULL,
    quantity INTEGER NOT NULL,
    price NUMERIC(10, 2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_orders_user_id ON orders(user_id);
CREATE INDEX idx_order_items_order_id ON order_items(order_id);
```

### Notification Service Database (notificationdb)

```sql
CREATE TABLE notification_logs (
    id VARCHAR(36) PRIMARY KEY,
    order_id VARCHAR(36) NOT NULL,
    user_email VARCHAR(255) NOT NULL,
    notification_type VARCHAR(50) NOT NULL DEFAULT 'order_confirmation',
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    sent_at TIMESTAMP,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_notification_logs_order_id ON notification_logs(order_id);
```

## Design Decisions

### 1. Database Per Service Pattern

**Decision**: Each microservice has its own PostgreSQL database instance.

**Rationale**:
- **Loose Coupling**: Services can evolve independently
- **Technology Flexibility**: Each service can choose optimal database technology
- **Fault Isolation**: Database failure affects only one service
- **Scalability**: Databases can be scaled independently

**Trade-offs**:
- Increased infrastructure complexity
- No distributed transactions (compensating transactions needed)
- More resource consumption

### 2. JWT-Based Authentication

**Decision**: Use JWT tokens for stateless authentication.

**Rationale**:
- **Stateless**: No session storage required
- **Scalable**: Works well with multiple service instances
- **Cross-Service**: Token can be validated by any service
- **Standard**: Industry-standard approach

**Implementation**:
- User Service generates JWT on login
- Other services validate JWT using shared secret
- Token contains user ID and email
- 24-hour expiration (configurable)

### 3. Asynchronous Communication with RabbitMQ

**Decision**: Use RabbitMQ for order notifications instead of direct HTTP calls.

**Rationale**:
- **Decoupling**: Order Service doesn't need to know about Notification Service
- **Reliability**: Messages are persisted and retried on failure
- **Scalability**: Multiple consumers can process messages
- **Resilience**: System continues working if Notification Service is down

**Alternative Considered**: HTTP webhooks (rejected due to tight coupling)

### 4. Kubernetes Namespaces

**Decision**: Organize resources into logical namespaces (backend, database, messaging, monitoring).

**Rationale**:
- **Organization**: Clear separation of concerns
- **Security**: Network policies can be applied per namespace
- **Resource Management**: Quotas and limits per namespace
- **Multi-tenancy**: Easier to manage multiple environments

### 5. Health Checks and Readiness Probes

**Decision**: Implement `/health` endpoints with database connectivity checks.

**Rationale**:
- **Self-Healing**: Kubernetes restarts unhealthy pods
- **Zero-Downtime**: Traffic only routed to ready pods
- **Monitoring**: Health status visible in Kubernetes

### 6. Prometheus Metrics

**Decision**: Export metrics from all services using prometheus-flask-exporter.

**Rationale**:
- **Observability**: Understand system behavior
- **Alerting**: Detect issues proactively
- **Capacity Planning**: Understand resource usage
- **Industry Standard**: Prometheus is de facto standard

## Security Considerations

### 1. Secrets Management

- Database passwords stored in Kubernetes Secrets
- JWT secret shared via Kubernetes Secret
- Secrets mounted as environment variables
- **Production Recommendation**: Use external secret management (Vault, AWS Secrets Manager)

### 2. Network Security

- Services communicate within cluster network
- Only Ingress exposes services externally
- Database and RabbitMQ not exposed outside cluster
- **Production Recommendation**: Implement Network Policies

### 3. Authentication & Authorization

- JWT tokens for authentication
- Admin role check for product management
- User-specific order access (users can only see their orders)
- **Production Recommendation**: Implement RBAC with proper role management

### 4. Container Security

- Non-root user in Docker containers
- Multi-stage builds to minimize image size
- Minimal base images (Alpine)
- **Production Recommendation**: Image scanning, signed images

## Scalability Patterns

### Horizontal Scaling

All stateless services (User, Product, Order) can be scaled horizontally:

```bash
kubectl scale deployment user-service -n backend --replicas=10
```

### Database Scaling

Current setup uses single PostgreSQL instances. For production:

- **Read Replicas**: For read-heavy workloads
- **Connection Pooling**: PgBouncer for connection management
- **Sharding**: For very large datasets

### Message Queue Scaling

RabbitMQ can be scaled with clustering:

- Multiple RabbitMQ nodes for high availability
- Queue mirroring for redundancy
- Multiple Notification Service consumers for throughput

## Monitoring Strategy

### Metrics Collected

- **Request Rate**: Requests per second per service
- **Response Time**: Latency percentiles (p50, p95, p99)
- **Error Rate**: 4xx and 5xx responses
- **Resource Usage**: CPU, memory, disk I/O

### Alerting (Recommended)

- High error rate (> 5%)
- High latency (p95 > 1s)
- Service unavailability
- Database connection failures

## Deployment Strategy

### Rolling Updates

- Zero-downtime deployments
- Gradual rollout (25% at a time)
- Automatic rollback on failure
- Health checks ensure traffic only to healthy pods

### Blue-Green Deployment (Future)

- Deploy new version alongside old
- Switch traffic after validation
- Quick rollback if issues found

## Future Enhancements

1. **API Gateway**: Kong or Ambassador for advanced routing
2. **Service Mesh**: Istio for traffic management and security
3. **Distributed Tracing**: Jaeger for request tracing
4. **Centralized Logging**: ELK stack or Loki
5. **Auto-scaling**: HPA based on CPU/memory or custom metrics
6. **CI/CD Pipeline**: GitHub Actions or GitLab CI
7. **Database Migrations**: Alembic or Flyway
8. **API Versioning**: Support multiple API versions
9. **Rate Limiting**: Protect against abuse
10. **Caching**: Redis for frequently accessed data

## Technology Choices

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| Backend Framework | Flask | Lightweight, easy to learn, production-ready |
| Database | PostgreSQL | ACID compliance, robust, widely used |
| Message Queue | RabbitMQ | Reliable, easier than Kafka for this use case |
| Container Runtime | Docker | Industry standard |
| Orchestration | Kubernetes | De facto standard for container orchestration |
| Monitoring | Prometheus + Grafana | Open source, powerful, widely adopted |
| Ingress | Nginx | High performance, mature |

## Conclusion

This architecture demonstrates production-ready microservices patterns while remaining accessible for learning. It balances complexity with practicality, providing a solid foundation for understanding modern cloud-native applications.

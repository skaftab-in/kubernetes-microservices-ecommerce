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

## Pros and Cons of Architecture

### Pros

1.  **Scalability**: Each service can be scaled independently based on demand. For example, if the Order Service experiences high traffic, it can be scaled up without affecting the User Service.
2.  **Fault Isolation**: A failure in one service (e.g., Notification Service) does not bring down the entire system. The Order Service can continue to accept orders, and notifications will be processed when the service recovers.
3.  **Technology Agnostic**: Different services can be built using different technologies (languages, frameworks, databases) best suited for their specific task.
4.  **Deployment Independence**: Services can be deployed and updated independently, enabling faster release cycles and continuous deployment.
5.  **Organizational Alignment**: Teams can be organized around specific business capabilities (e.g., a team for "Orders", a team for "Users").

### Cons

1.  **Complexity**: Microservices introduce significant complexity in terms of deployment, monitoring, and debugging. Distributed systems are inherently harder to manage than monolithic applications.
2.  **Data Consistency**: Maintaining data consistency across multiple databases is challenging. There are no distributed transactions (ACID across services), so eventual consistency models must be used.
3.  **Network Latency**: Communication between services happens over the network, introducing latency compared to in-process function calls in a monolith.
4.  **Operational Overhead**: Requires a robust infrastructure (Kubernetes) and DevOps practices (CI/CD, monitoring) to manage effectively.
5.  **Testing**: Integration and end-to-end testing are more difficult due to the number of moving parts and dependencies.

## Monitoring Architecture

The monitoring system is designed to provide full visibility into the health and performance of the microservices.

### Components

-   **Prometheus**: The core metric collection engine. It scrapes metrics from all services every 15 seconds.
-   **Grafana**: The visualization layer. It connects to Prometheus and provides dashboards for real-time monitoring.
-   **Exporters**:
    -   **Application Metrics**: `prometheus-flask-exporter` in each service exposes request rates, latency, and error counts.
    -   **Kubernetes Metrics**: `kube-state-metrics` (optional) exposes cluster-level metrics (pod status, resource usage).
    -   **Node Metrics**: `node-exporter` (optional) exposes hardware metrics (CPU, memory, disk).

### Key Metrics Monitored

1.  **Service Health**: `up` metric indicates if the service is reachable.
2.  **Traffic**: `flask_http_request_total` tracks the volume of requests.
3.  **Latency**: `flask_http_request_duration_seconds` tracks how long requests take.
4.  **Errors**: HTTP 5xx and 4xx status codes indicate failures.
5.  **Saturation**: Memory and CPU usage indicate resource constraints.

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

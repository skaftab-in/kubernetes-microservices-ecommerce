# Deployment Guide for Minikube

This guide provides step-by-step instructions for deploying the microservices application on Minikube.

## Prerequisites

### System Requirements

- **CPU**: 4 cores minimum
- **RAM**: 8GB minimum
- **Disk**: 20GB free space
- **OS**: Linux, macOS, or Windows with WSL2

### Required Software

1. **Minikube** (v1.30+)
   ```bash
   curl -LO https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64
   sudo install minikube-linux-amd64 /usr/local/bin/minikube
   ```

2. **kubectl** (v1.27+)
   ```bash
   curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
   sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl
   ```

3. **Docker** (v20.10+)
   ```bash
   # Follow official Docker installation guide for your OS
   # https://docs.docker.com/engine/install/
   ```

### Verify Installation

```bash
minikube version
kubectl version --client
docker --version
```

---

## Step 1: Start Minikube Cluster

Start Minikube with sufficient resources:

```bash
minikube start --cpus=4 --memory=8192 --disk-size=20g
```

**Expected Output:**
```
😄  minikube v1.32.0 on Ubuntu 22.04
✨  Automatically selected the docker driver
👍  Starting control plane node minikube in cluster minikube
🚜  Pulling base image ...
🔥  Creating docker container (CPUs=4, Memory=8192MB) ...
🐳  Preparing Kubernetes v1.28.3 on Docker 24.0.7 ...
🔗  Configuring bridge CNI (Container Networking Interface) ...
🔎  Verifying Kubernetes components...
🌟  Enabled addons: storage-provisioner, default-storageclass
🏄  Done! kubectl is now configured to use "minikube" cluster
```

Verify cluster is running:

```bash
kubectl cluster-info
kubectl get nodes
```

---

## Step 2: Enable Required Addons

Enable Nginx Ingress and Metrics Server:

```bash
minikube addons enable ingress
minikube addons enable metrics-server
```

Verify addons are enabled:

```bash
minikube addons list | grep -E "ingress|metrics-server"
```

---

## Step 3: Build Docker Images

Navigate to project directory and build all images:

```bash
cd /home/aftab/Desktop/micro-service
./scripts/build-images.sh
```

This script:
1. Configures Docker to use Minikube's Docker daemon
2. Builds all 4 microservice images
3. Tags images as `latest`

**Expected Output:**
```
🐳 Building Docker images for microservices...
==============================================
📦 Building User Service...
📦 Building Product Service...
📦 Building Order Service...
📦 Building Notification Service...
✅ All images built successfully!
```

Verify images:

```bash
eval $(minikube docker-env)
docker images | grep -E "user-service|product-service|order-service|notification-service"
```

---

## Step 4: Deploy to Kubernetes

Run the deployment script:

```bash
./scripts/deploy-all.sh
```

This script performs the following in order:

1. **Creates Namespaces** (backend, database, messaging, monitoring)
2. **Creates Secrets** (database passwords, JWT secret, RabbitMQ credentials)
3. **Deploys PostgreSQL Databases** (4 instances with persistent volumes)
4. **Deploys RabbitMQ** (message queue with management UI)
5. **Deploys Microservices** (User, Product, Order, Notification)
6. **Deploys Ingress** (Nginx routing)
7. **Deploys Monitoring** (Prometheus and Grafana)

**Expected Duration**: 3-5 minutes

### Monitor Deployment Progress

Watch pods being created:

```bash
watch kubectl get pods --all-namespaces
```

Wait for all pods to be in `Running` state.

---

## Step 5: Configure Host Entry

Add Minikube IP to your hosts file:

```bash
echo "$(minikube ip) microservices.local" | sudo tee -a /etc/hosts
```

Verify:

```bash
cat /etc/hosts | grep microservices.local
```

---

## Step 6: Initialize Sample Data

Seed databases with test data:

```bash
./scripts/init-data.sh
```

This creates:
- 1 admin user (`admin@example.com` / `admin123`)
- 2 regular users
- 5 sample products

---

## Step 7: Verify Deployment

### Check All Pods

```bash
kubectl get pods --all-namespaces
```

All pods should show `Running` status.

### Check Services

```bash
kubectl get services --all-namespaces
```

### Test API Endpoints

```bash
# Health check
curl http://microservices.local/api/users/health

# Get products
curl http://microservices.local/api/products
```

---

## Access URLs

After successful deployment:

### API Gateway (Ingress)
```
http://microservices.local
```

### RabbitMQ Management UI
```
http://$(minikube ip):30672
Username: admin
Password: rabbitmq_password_123
```

### Prometheus
```
http://$(minikube ip):30090
```

### Grafana
```
http://$(minikube ip):30300
Username: admin
Password: admin123
```

---

## Testing the Application

### 1. User Registration and Login

```bash
# Register
curl -X POST http://microservices.local/api/users/signup \
  -H "Content-Type: application/json" \
  -d '{
    "email": "newuser@example.com",
    "password": "password123",
    "full_name": "New User"
  }'

# Login
TOKEN=$(curl -X POST http://microservices.local/api/users/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "newuser@example.com",
    "password": "password123"
  }' | jq -r '.token')

echo "Token: $TOKEN"
```

### 2. Browse Products

```bash
# Get all products
curl http://microservices.local/api/products | jq

# Get specific product
PRODUCT_ID=$(curl http://microservices.local/api/products | jq -r '.products[0].id')
curl http://microservices.local/api/products/$PRODUCT_ID | jq
```

### 3. Place an Order

```bash
# Create order
curl -X POST http://microservices.local/api/orders \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"items\": [
      {
        \"product_id\": \"$PRODUCT_ID\",
        \"quantity\": 2
      }
    ]
  }" | jq
```

### 4. Check Notification

View notification service logs to see email notification:

```bash
kubectl logs -n backend -l app=notification-service --tail=50
```

---

## Scaling Services

### Horizontal Scaling

Scale any service to handle more load:

```bash
# Scale User Service to 5 replicas
kubectl scale deployment user-service -n backend --replicas=5

# Verify scaling
kubectl get pods -n backend -l app=user-service
```

### Verify Load Balancing

Make multiple requests and check which pod handles them:

```bash
for i in {1..10}; do
  curl -s http://microservices.local/api/users/health | jq
done
```

---

## Rolling Updates

### Update a Service

1. Make code changes to a service
2. Build new image with version tag:

```bash
cd services/user-service
docker build -t user-service:v2 .
```

3. Update deployment:

```bash
kubectl set image deployment/user-service user-service=user-service:v2 -n backend
```

4. Monitor rollout:

```bash
kubectl rollout status deployment/user-service -n backend
```

### Rollback if Needed

```bash
kubectl rollout undo deployment/user-service -n backend
```

---

## Monitoring and Observability

### View Logs

```bash
# Specific service
kubectl logs -n backend -l app=user-service --tail=100

# Follow logs
kubectl logs -n backend -l app=order-service -f

# All services
kubectl logs -n backend --all-containers=true --tail=50
```

### Check Metrics in Prometheus

1. Open Prometheus: `http://$(minikube ip):30090`
2. Try queries:
   - `flask_http_request_total` - Total requests
   - `flask_http_request_duration_seconds` - Request duration
   - `up` - Service availability

### Visualize in Grafana

1. Open Grafana: `http://$(minikube ip):30300`
2. Login (admin/admin123)
3. Create dashboard with Prometheus datasource
4. Add panels for:
   - Request rate per service
   - Response time (p95, p99)
   - Error rate

---

## Troubleshooting

### Pods Not Starting

```bash
# Check pod status
kubectl get pods -n backend

# Describe pod for events
kubectl describe pod <pod-name> -n backend

# Check logs
kubectl logs <pod-name> -n backend
```

### Database Connection Issues

```bash
# Check database pods
kubectl get pods -n database

# Test database connectivity
kubectl exec -it postgres-user-0 -n database -- psql -U postgres -d userdb -c "SELECT 1"
```

### Ingress Not Working

```bash
# Check ingress status
kubectl get ingress -n backend

# Check ingress controller
kubectl get pods -n ingress-nginx

# Verify host entry
ping microservices.local
```

### RabbitMQ Connection Issues

```bash
# Check RabbitMQ pod
kubectl get pods -n messaging

# Check RabbitMQ logs
kubectl logs -n messaging -l app=rabbitmq

# Access RabbitMQ management UI
open http://$(minikube ip):30672
```

### Image Pull Errors

If you see `ImagePullBackOff`:

```bash
# Make sure you're using Minikube's Docker daemon
eval $(minikube docker-env)

# Rebuild images
./scripts/build-images.sh

# Restart pods
kubectl rollout restart deployment/user-service -n backend
```

---

## Cleanup

### Remove All Resources

```bash
./scripts/cleanup.sh
```

### Stop Minikube

```bash
minikube stop
```

### Delete Minikube Cluster

```bash
minikube delete
```

---

## Production Considerations

When deploying to production (EKS, GKE, AKS):

1. **Use External Databases**: Managed PostgreSQL (RDS, Cloud SQL)
2. **Managed Message Queue**: Amazon MQ, Cloud Pub/Sub
3. **External Secrets**: AWS Secrets Manager, HashiCorp Vault
4. **Load Balancer**: Cloud provider load balancer instead of NodePort
5. **TLS/SSL**: Enable HTTPS with cert-manager
6. **Persistent Volumes**: Use cloud provider storage classes
7. **Auto-scaling**: Configure HPA based on metrics
8. **Monitoring**: Use cloud-native monitoring (CloudWatch, Stackdriver)
9. **CI/CD**: Automate deployments with GitOps (ArgoCD, Flux)
10. **Network Policies**: Implement strict network segmentation

---

## Next Steps

1. **Explore Monitoring**: Create custom Grafana dashboards
2. **Test Scaling**: Simulate load and observe auto-scaling
3. **Practice Rollbacks**: Deploy bad version and rollback
4. **Customize**: Add new features to services
5. **Learn More**: Study Kubernetes concepts (StatefulSets, DaemonSets, etc.)

---

## Additional Resources

- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [Minikube Documentation](https://minikube.sigs.k8s.io/docs/)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [RabbitMQ Documentation](https://www.rabbitmq.com/documentation.html)
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)

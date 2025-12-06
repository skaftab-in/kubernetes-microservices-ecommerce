# Using the E-Commerce Web Application

## Quick Start

1. **Open your browser** and navigate to:
   ```
   http://microservices.local
   ```

2. **You'll see a beautiful e-commerce website** with a purple gradient background!

## Features You Can Test

### 1. Browse Products
- The homepage shows all available products
- Each product displays:
  - Category badge
  - Product name and description
  - Price
  - Stock quantity
  - "Add to Cart" button

### 2. User Authentication

**Login with Pre-created Admin Account:**
- Click "Login" button in the top right
- Email: `admin@example.com`
- Password: `admin123`

**Or Create a New Account:**
- Click "Sign Up" button
- Enter your full name, email, and password
- After signup, login with your credentials

### 3. Shopping Cart
- Click "Add to Cart" on any product
- Click the "🛒 Cart" badge to view your cart
- You'll see:
  - All items in your cart
  - Quantity for each item
  - Total price
  - Remove button for each item

### 4. Place an Order
- Add products to your cart
- Click "Checkout" in the cart panel
- **Note:** You must be logged in to checkout
- After successful checkout:
  - Your cart will be cleared
  - Order will appear in "My Orders" section
  - Notification service will log the order (check logs)

### 5. View Your Orders
- After logging in, scroll down to see "My Orders" section
- Each order shows:
  - Order ID
  - Status (confirmed)
  - Date placed
  - Items ordered with quantities
  - Total amount

## Testing the Microservices

### User Service
- **Sign Up**: Creates a new user in the User Service database
- **Login**: Authenticates and returns a JWT token
- **Profile**: Token is stored and used for authenticated requests

### Product Service
- **Browse Products**: Fetches all products from Product Service
- **Categories**: Products are organized by category (Electronics, Accessories)

### Order Service
- **Create Order**: When you checkout, it:
  1. Validates products with Product Service
  2. Creates order in Order Service database
  3. Publishes message to RabbitMQ

### Notification Service
- **Order Notifications**: After placing an order, check the logs:
  ```bash
  kubectl logs -n backend -l app=notification-service --tail=20
  ```
  You'll see the notification being processed!

## Pre-loaded Test Data

The system comes with:
- **3 Users**:
  - admin@example.com / admin123
  - john@example.com / password123
  - jane@example.com / password123

- **5 Products**:
  - Laptop ($999.99)
  - Wireless Mouse ($29.99)
  - USB-C Cable ($14.99)
  - Mechanical Keyboard ($149.99)
  - Monitor ($399.99)

## Troubleshooting

### Can't access http://microservices.local
Make sure you added the host entry:
```bash
echo "$(minikube ip) microservices.local" | sudo tee -a /etc/hosts
```

### Products not loading
Check if all services are running:
```bash
kubectl get pods -n backend
```

### Login not working
Verify the User Service is running:
```bash
kubectl logs -n backend -l app=user-service --tail=20
```

### Order placement fails
Check Order Service logs:
```bash
kubectl logs -n backend -l app=order-service --tail=20
```

## What's Happening Behind the Scenes

When you use the web app, here's what happens:

1. **Browse Products**: 
   - Frontend → Ingress → Product Service → PostgreSQL

2. **Login**:
   - Frontend → Ingress → User Service → PostgreSQL
   - Returns JWT token stored in browser

3. **Add to Cart**:
   - Stored locally in browser (no API call)

4. **Checkout**:
   - Frontend → Ingress → Order Service
   - Order Service → Product Service (validate products)
   - Order Service → PostgreSQL (save order)
   - Order Service → RabbitMQ (publish notification)
   - RabbitMQ → Notification Service
   - Notification Service → PostgreSQL (log notification)

5. **View Orders**:
   - Frontend → Ingress → Order Service → PostgreSQL

## Monitoring Your Activity

### Check RabbitMQ Messages
```
http://$(minikube ip):30672
Username: admin
Password: rabbitmq_password_123
```

### View Prometheus Metrics
```
http://$(minikube ip):30090
```
Try queries like:
- `flask_http_request_total` - Total requests
- `flask_http_request_duration_seconds` - Response times

### Grafana Dashboards
```
http://$(minikube ip):30300
Username: admin
Password: admin123
```

## Tips for DevOps Testing

1. **Scale the frontend**:
   ```bash
   kubectl scale deployment frontend -n backend --replicas=5
   ```

2. **Watch real-time logs**:
   ```bash
   kubectl logs -n backend -l app=order-service -f
   ```

3. **Test high availability**: Delete a pod and watch it recreate:
   ```bash
   kubectl delete pod -n backend -l app=user-service --force
   ```

4. **Monitor resource usage**:
   ```bash
   kubectl top pods -n backend
   ```

Enjoy testing your microservices application! 🚀

# API Documentation

Complete API reference for all microservices.

## Base URL

```
http://microservices.local
```

## Authentication

Most endpoints require JWT authentication. Include the token in the Authorization header:

```
Authorization: Bearer <your-jwt-token>
```

---

## User Service API

### POST /api/users/signup

Create a new user account.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "securepassword",
  "full_name": "John Doe"
}
```

**Response (201 Created):**
```json
{
  "message": "User created successfully",
  "user": {
    "id": "uuid-here",
    "email": "user@example.com",
    "full_name": "John Doe",
    "created_at": "2024-01-01T12:00:00",
    "updated_at": "2024-01-01T12:00:00"
  }
}
```

**Error Responses:**
- `400 Bad Request`: Missing required fields
- `409 Conflict`: Email already registered

---

### POST /api/users/login

Authenticate and receive JWT token.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "securepassword"
}
```

**Response (200 OK):**
```json
{
  "message": "Login successful",
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": {
    "id": "uuid-here",
    "email": "user@example.com",
    "full_name": "John Doe",
    "created_at": "2024-01-01T12:00:00",
    "updated_at": "2024-01-01T12:00:00"
  }
}
```

**Error Responses:**
- `400 Bad Request`: Missing email or password
- `401 Unauthorized`: Invalid credentials

---

### GET /api/users/profile

Get current user's profile. **Requires Authentication**

**Headers:**
```
Authorization: Bearer <token>
```

**Response (200 OK):**
```json
{
  "user": {
    "id": "uuid-here",
    "email": "user@example.com",
    "full_name": "John Doe",
    "created_at": "2024-01-01T12:00:00",
    "updated_at": "2024-01-01T12:00:00"
  }
}
```

**Error Responses:**
- `401 Unauthorized`: Missing or invalid token

---

### PUT /api/users/profile

Update user profile. **Requires Authentication**

**Headers:**
```
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "full_name": "Updated Name",
  "password": "newpassword"  // optional
}
```

**Response (200 OK):**
```json
{
  "message": "Profile updated successfully",
  "user": {
    "id": "uuid-here",
    "email": "user@example.com",
    "full_name": "Updated Name",
    "created_at": "2024-01-01T12:00:00",
    "updated_at": "2024-01-02T10:30:00"
  }
}
```

---

## Product Service API

### GET /api/products

Get all products with pagination.

**Query Parameters:**
- `page` (optional, default: 1): Page number
- `page_size` (optional, default: 20, max: 100): Items per page
- `category` (optional): Filter by category

**Example:**
```
GET /api/products?page=1&page_size=10&category=Electronics
```

**Response (200 OK):**
```json
{
  "products": [
    {
      "id": "uuid-here",
      "name": "Laptop",
      "description": "High-performance laptop",
      "price": 999.99,
      "stock_quantity": 50,
      "category": "Electronics",
      "created_at": "2024-01-01T12:00:00",
      "updated_at": "2024-01-01T12:00:00"
    }
  ],
  "total": 100,
  "page": 1,
  "page_size": 10,
  "total_pages": 10
}
```

---

### GET /api/products/:id

Get product details by ID.

**Response (200 OK):**
```json
{
  "product": {
    "id": "uuid-here",
    "name": "Laptop",
    "description": "High-performance laptop",
    "price": 999.99,
    "stock_quantity": 50,
    "category": "Electronics",
    "created_at": "2024-01-01T12:00:00",
    "updated_at": "2024-01-01T12:00:00"
  }
}
```

**Error Responses:**
- `404 Not Found`: Product not found

---

### GET /api/products/category/:category

Get products by category with pagination.

**Query Parameters:**
- `page` (optional): Page number
- `page_size` (optional): Items per page

**Response (200 OK):**
```json
{
  "products": [...],
  "category": "Electronics",
  "total": 50,
  "page": 1,
  "page_size": 20,
  "total_pages": 3
}
```

---

### POST /api/products

Create a new product. **Requires Admin Authentication**

**Headers:**
```
Authorization: Bearer <admin-token>
```

**Request Body:**
```json
{
  "name": "New Product",
  "description": "Product description",
  "price": 99.99,
  "stock_quantity": 100,
  "category": "Electronics"
}
```

**Response (201 Created):**
```json
{
  "message": "Product created successfully",
  "product": {
    "id": "uuid-here",
    "name": "New Product",
    "description": "Product description",
    "price": 99.99,
    "stock_quantity": 100,
    "category": "Electronics",
    "created_at": "2024-01-01T12:00:00",
    "updated_at": "2024-01-01T12:00:00"
  }
}
```

**Error Responses:**
- `400 Bad Request`: Missing required fields or invalid price
- `401 Unauthorized`: Missing or invalid token
- `403 Forbidden`: Not an admin user

---

### PUT /api/products/:id

Update product. **Requires Admin Authentication**

**Headers:**
```
Authorization: Bearer <admin-token>
```

**Request Body:**
```json
{
  "name": "Updated Product",
  "price": 149.99,
  "stock_quantity": 75
}
```

**Response (200 OK):**
```json
{
  "message": "Product updated successfully",
  "product": {...}
}
```

**Error Responses:**
- `404 Not Found`: Product not found
- `403 Forbidden`: Not an admin user

---

### DELETE /api/products/:id

Delete product. **Requires Admin Authentication**

**Headers:**
```
Authorization: Bearer <admin-token>
```

**Response (200 OK):**
```json
{
  "message": "Product deleted successfully"
}
```

**Error Responses:**
- `404 Not Found`: Product not found
- `403 Forbidden`: Not an admin user

---

## Order Service API

### POST /api/orders

Create a new order. **Requires Authentication**

**Headers:**
```
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "items": [
    {
      "product_id": "uuid-here",
      "quantity": 2
    },
    {
      "product_id": "another-uuid",
      "quantity": 1
    }
  ]
}
```

**Response (201 Created):**
```json
{
  "message": "Order created successfully",
  "order": {
    "id": "uuid-here",
    "user_id": "user-uuid",
    "total_amount": 129.98,
    "status": "confirmed",
    "items": [
      {
        "id": "item-uuid",
        "product_id": "product-uuid",
        "product_name": "Laptop",
        "quantity": 2,
        "price": 999.99,
        "subtotal": 1999.98
      }
    ],
    "created_at": "2024-01-01T12:00:00",
    "updated_at": "2024-01-01T12:00:00"
  }
}
```

**Error Responses:**
- `400 Bad Request`: Missing items, product not found, or insufficient stock
- `401 Unauthorized`: Missing or invalid token

---

### GET /api/orders

Get current user's orders. **Requires Authentication**

**Headers:**
```
Authorization: Bearer <token>
```

**Query Parameters:**
- `page` (optional): Page number
- `page_size` (optional): Items per page

**Response (200 OK):**
```json
{
  "orders": [
    {
      "id": "uuid-here",
      "user_id": "user-uuid",
      "total_amount": 129.98,
      "status": "confirmed",
      "items": [...],
      "created_at": "2024-01-01T12:00:00",
      "updated_at": "2024-01-01T12:00:00"
    }
  ],
  "total": 5,
  "page": 1,
  "page_size": 20,
  "total_pages": 1
}
```

---

### GET /api/orders/:id

Get order details by ID. **Requires Authentication**

**Headers:**
```
Authorization: Bearer <token>
```

**Response (200 OK):**
```json
{
  "order": {
    "id": "uuid-here",
    "user_id": "user-uuid",
    "total_amount": 129.98,
    "status": "confirmed",
    "items": [...],
    "created_at": "2024-01-01T12:00:00",
    "updated_at": "2024-01-01T12:00:00"
  }
}
```

**Error Responses:**
- `403 Forbidden`: Order belongs to another user
- `404 Not Found`: Order not found

---

## Health Check Endpoints

All services expose a health check endpoint:

### GET /health

**Response (200 OK):**
```json
{
  "status": "healthy",
  "service": "user-service",
  "timestamp": "2024-01-01T12:00:00"
}
```

**Response (503 Service Unavailable):**
```json
{
  "status": "unhealthy",
  "service": "user-service",
  "error": "Database connection failed",
  "timestamp": "2024-01-01T12:00:00"
}
```

---

## Error Response Format

All errors follow a consistent format:

```json
{
  "error": "Error message describing what went wrong"
}
```

### Common HTTP Status Codes

- `200 OK`: Request successful
- `201 Created`: Resource created successfully
- `400 Bad Request`: Invalid request data
- `401 Unauthorized`: Missing or invalid authentication
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource not found
- `409 Conflict`: Resource already exists
- `500 Internal Server Error`: Server error

---

## Rate Limiting

Currently not implemented. For production, consider implementing rate limiting to prevent abuse.

## API Versioning

Current version: v1 (implicit in URLs)

Future versions would use: `/api/v2/users/...`

---

## Testing with cURL

### Example: Complete User Flow

```bash
# 1. Sign up
curl -X POST http://microservices.local/api/users/signup \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"pass123","full_name":"Test User"}'

# 2. Login and save token
TOKEN=$(curl -X POST http://microservices.local/api/users/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"pass123"}' \
  | jq -r '.token')

# 3. Get profile
curl -X GET http://microservices.local/api/users/profile \
  -H "Authorization: Bearer $TOKEN"

# 4. Get products
curl -X GET http://microservices.local/api/products

# 5. Create order
curl -X POST http://microservices.local/api/orders \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"items":[{"product_id":"<product-id>","quantity":1}]}'

# 6. Get my orders
curl -X GET http://microservices.local/api/orders \
  -H "Authorization: Bearer $TOKEN"
```

---

## Postman Collection

Import the Postman collection from `tests/postman/microservices-collection.json` for a complete set of pre-configured API requests with automated tests.

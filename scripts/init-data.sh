#!/bin/bash

# Initialize databases with sample data for testing

set -e

echo "🌱 Initializing databases with sample data..."
echo "============================================="

MINIKUBE_IP=$(minikube ip)

# Wait for services to be ready
echo "⏳ Waiting for services to be available..."
sleep 10

# Function to make API calls
api_call() {
    local method=$1
    local endpoint=$2
    local data=$3
    local token=$4
    
    if [ -n "$token" ]; then
        curl -s -X $method "http://microservices.local$endpoint" \
            -H "Content-Type: application/json" \
            -H "Authorization: Bearer $token" \
            -d "$data"
    else
        curl -s -X $method "http://microservices.local$endpoint" \
            -H "Content-Type: application/json" \
            -d "$data"
    fi
}

echo ""
echo "👤 Creating admin user..."
ADMIN_RESPONSE=$(api_call POST "/api/users/signup" '{
    "email": "admin@example.com",
    "password": "admin123",
    "full_name": "Admin User"
}')
echo "✅ Admin user created"

echo ""
echo "🔑 Logging in as admin..."
LOGIN_RESPONSE=$(api_call POST "/api/users/login" '{
    "email": "admin@example.com",
    "password": "admin123"
}')
ADMIN_TOKEN=$(echo $LOGIN_RESPONSE | grep -o '"token":"[^"]*' | cut -d'"' -f4)
echo "✅ Admin logged in"

echo ""
echo "📦 Creating sample products..."

api_call POST "/api/products" '{
    "name": "Laptop",
    "description": "High-performance laptop",
    "price": 999.99,
    "stock_quantity": 50,
    "category": "Electronics"
}' "$ADMIN_TOKEN"
echo "✅ Created: Laptop"

api_call POST "/api/products" '{
    "name": "Wireless Mouse",
    "description": "Ergonomic wireless mouse",
    "price": 29.99,
    "stock_quantity": 200,
    "category": "Electronics"
}' "$ADMIN_TOKEN"
echo "✅ Created: Wireless Mouse"

api_call POST "/api/products" '{
    "name": "USB-C Cable",
    "description": "Fast charging USB-C cable",
    "price": 14.99,
    "stock_quantity": 500,
    "category": "Accessories"
}' "$ADMIN_TOKEN"
echo "✅ Created: USB-C Cable"

api_call POST "/api/products" '{
    "name": "Mechanical Keyboard",
    "description": "RGB mechanical keyboard",
    "price": 149.99,
    "stock_quantity": 75,
    "category": "Electronics"
}' "$ADMIN_TOKEN"
echo "✅ Created: Mechanical Keyboard"

api_call POST "/api/products" '{
    "name": "Monitor",
    "description": "27-inch 4K monitor",
    "price": 399.99,
    "stock_quantity": 30,
    "category": "Electronics"
}' "$ADMIN_TOKEN"
echo "✅ Created: Monitor"

echo ""
echo "👥 Creating regular users..."

api_call POST "/api/users/signup" '{
    "email": "john@example.com",
    "password": "password123",
    "full_name": "John Doe"
}'
echo "✅ Created: John Doe"

api_call POST "/api/users/signup" '{
    "email": "jane@example.com",
    "password": "password123",
    "full_name": "Jane Smith"
}'
echo "✅ Created: Jane Smith"

echo ""
echo "✅ Database initialization complete!"
echo ""
echo "📊 Summary:"
echo "  - 1 admin user (admin@example.com / admin123)"
echo "  - 2 regular users"
echo "  - 5 products"

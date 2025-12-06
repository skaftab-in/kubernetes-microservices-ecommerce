import pytest
import json
from unittest.mock import patch, MagicMock
from app import app, db
from models import Order, OrderItem

@pytest.fixture
def client():
    """Create test client"""
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['JWT_SECRET_KEY'] = 'test-secret-key'
    app.config['PRODUCT_SERVICE_URL'] = 'http://test-product-service'
    
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client
        with app.app_context():
            db.drop_all()

@pytest.fixture
def user_token():
    """Generate user JWT token for testing"""
    import jwt
    from datetime import datetime, timedelta
    
    token = jwt.encode({
        'user_id': 'test-user-id',
        'email': 'user@example.com',
        'exp': datetime.utcnow() + timedelta(hours=1)
    }, 'test-secret-key', algorithm='HS256')
    
    return token

@pytest.fixture
def mock_product_response():
    """Mock product service response"""
    return {
        'id': 'product-123',
        'name': 'Test Product',
        'price': 29.99,
        'stock_quantity': 100,
        'category': 'Electronics'
    }

def test_health_check(client):
    """Test health check endpoint"""
    response = client.get('/health')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'healthy'
    assert data['service'] == 'order-service'

@patch('product_client.requests.get')
@patch('rabbitmq_publisher.rabbitmq_publisher.publish_order_notification')
def test_create_order_success(mock_rabbitmq, mock_product_get, client, user_token, mock_product_response):
    """Test successful order creation"""
    # Mock product service response
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {'product': mock_product_response}
    mock_product_get.return_value = mock_response
    
    # Mock RabbitMQ
    mock_rabbitmq.return_value = True
    
    # Create order
    order_data = {
        'items': [
            {'product_id': 'product-123', 'quantity': 2}
        ]
    }
    
    response = client.post('/api/orders',
                          data=json.dumps(order_data),
                          content_type='application/json',
                          headers={'Authorization': f'Bearer {user_token}'})
    
    assert response.status_code == 201
    data = json.loads(response.data)
    assert data['message'] == 'Order created successfully'
    assert len(data['order']['items']) == 1
    assert data['order']['status'] == 'confirmed'

def test_create_order_without_token(client):
    """Test creating order without authentication"""
    order_data = {
        'items': [
            {'product_id': 'product-123', 'quantity': 1}
        ]
    }
    
    response = client.post('/api/orders',
                          data=json.dumps(order_data),
                          content_type='application/json')
    assert response.status_code == 401

def test_create_order_empty_items(client, user_token):
    """Test creating order with no items"""
    order_data = {'items': []}
    
    response = client.post('/api/orders',
                          data=json.dumps(order_data),
                          content_type='application/json',
                          headers={'Authorization': f'Bearer {user_token}'})
    assert response.status_code == 400

@patch('product_client.requests.get')
def test_create_order_product_not_found(mock_product_get, client, user_token):
    """Test creating order with non-existent product"""
    # Mock product not found
    mock_response = MagicMock()
    mock_response.status_code = 404
    mock_product_get.return_value = mock_response
    
    order_data = {
        'items': [
            {'product_id': 'non-existent', 'quantity': 1}
        ]
    }
    
    response = client.post('/api/orders',
                          data=json.dumps(order_data),
                          content_type='application/json',
                          headers={'Authorization': f'Bearer {user_token}'})
    assert response.status_code == 400

@patch('product_client.requests.get')
def test_create_order_insufficient_stock(mock_product_get, client, user_token, mock_product_response):
    """Test creating order with insufficient stock"""
    # Mock product with low stock
    low_stock_product = mock_product_response.copy()
    low_stock_product['stock_quantity'] = 1
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {'product': low_stock_product}
    mock_product_get.return_value = mock_response
    
    order_data = {
        'items': [
            {'product_id': 'product-123', 'quantity': 10}
        ]
    }
    
    response = client.post('/api/orders',
                          data=json.dumps(order_data),
                          content_type='application/json',
                          headers={'Authorization': f'Bearer {user_token}'})
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'Insufficient stock' in data['error']

def test_get_user_orders(client, user_token):
    """Test getting user's orders"""
    response = client.get('/api/orders',
                         headers={'Authorization': f'Bearer {user_token}'})
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'orders' in data
    assert data['total'] == 0

def test_get_order_by_id(client, user_token):
    """Test getting order by ID"""
    # Create order directly in database
    with app.app_context():
        order = Order(user_id='test-user-id', total_amount=100.00)
        db.session.add(order)
        db.session.commit()
        order_id = order.id
    
    response = client.get(f'/api/orders/{order_id}',
                         headers={'Authorization': f'Bearer {user_token}'})
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['order']['id'] == order_id

def test_get_order_unauthorized(client, user_token):
    """Test getting order that belongs to another user"""
    # Create order for different user
    with app.app_context():
        order = Order(user_id='different-user-id', total_amount=100.00)
        db.session.add(order)
        db.session.commit()
        order_id = order.id
    
    response = client.get(f'/api/orders/{order_id}',
                         headers={'Authorization': f'Bearer {user_token}'})
    assert response.status_code == 403

def test_get_order_not_found(client, user_token):
    """Test getting non-existent order"""
    response = client.get('/api/orders/non-existent-id',
                         headers={'Authorization': f'Bearer {user_token}'})
    assert response.status_code == 404

def test_order_model():
    """Test Order model methods"""
    order = Order(user_id='user-123', total_amount=150.00, status='pending')
    assert order.user_id == 'user-123'
    assert float(order.total_amount) == 150.00
    assert order.status == 'pending'

def test_order_item_model():
    """Test OrderItem model methods"""
    item = OrderItem(
        order_id='order-123',
        product_id='product-456',
        product_name='Test Product',
        quantity=2,
        price=25.00
    )
    
    item_dict = item.to_dict()
    assert item_dict['quantity'] == 2
    assert item_dict['subtotal'] == 50.00

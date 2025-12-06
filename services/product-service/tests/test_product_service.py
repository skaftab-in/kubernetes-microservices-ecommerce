import pytest
import json
from app import app, db
from models import Product

@pytest.fixture
def client():
    """Create test client"""
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['JWT_SECRET_KEY'] = 'test-secret-key'
    
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client
        with app.app_context():
            db.drop_all()

@pytest.fixture
def sample_product_data():
    """Sample product data for testing"""
    return {
        'name': 'Test Product',
        'description': 'A test product description',
        'price': 29.99,
        'stock_quantity': 100,
        'category': 'Electronics'
    }

@pytest.fixture
def admin_token():
    """Generate admin JWT token for testing"""
    import jwt
    from datetime import datetime, timedelta
    
    token = jwt.encode({
        'user_id': 'admin-user-id',
        'email': 'admin@example.com',
        'exp': datetime.utcnow() + timedelta(hours=1)
    }, 'test-secret-key', algorithm='HS256')
    
    return token

@pytest.fixture
def regular_token():
    """Generate regular user JWT token for testing"""
    import jwt
    from datetime import datetime, timedelta
    
    token = jwt.encode({
        'user_id': 'regular-user-id',
        'email': 'user@example.com',
        'exp': datetime.utcnow() + timedelta(hours=1)
    }, 'test-secret-key', algorithm='HS256')
    
    return token

def test_health_check(client):
    """Test health check endpoint"""
    response = client.get('/health')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'healthy'
    assert data['service'] == 'product-service'

def test_get_products_empty(client):
    """Test getting products when none exist"""
    response = client.get('/api/products')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['products'] == []
    assert data['total'] == 0

def test_create_product_with_admin(client, admin_token, sample_product_data):
    """Test creating product with admin token"""
    response = client.post('/api/products',
                          data=json.dumps(sample_product_data),
                          content_type='application/json',
                          headers={'Authorization': f'Bearer {admin_token}'})
    assert response.status_code == 201
    data = json.loads(response.data)
    assert data['product']['name'] == sample_product_data['name']
    assert float(data['product']['price']) == sample_product_data['price']

def test_create_product_without_token(client, sample_product_data):
    """Test creating product without token"""
    response = client.post('/api/products',
                          data=json.dumps(sample_product_data),
                          content_type='application/json')
    assert response.status_code == 401

def test_create_product_with_regular_user(client, regular_token, sample_product_data):
    """Test creating product with non-admin token"""
    response = client.post('/api/products',
                          data=json.dumps(sample_product_data),
                          content_type='application/json',
                          headers={'Authorization': f'Bearer {regular_token}'})
    assert response.status_code == 403

def test_get_product_by_id(client, admin_token, sample_product_data):
    """Test getting product by ID"""
    # First create a product
    create_response = client.post('/api/products',
                                 data=json.dumps(sample_product_data),
                                 content_type='application/json',
                                 headers={'Authorization': f'Bearer {admin_token}'})
    product_id = json.loads(create_response.data)['product']['id']
    
    # Then get it
    response = client.get(f'/api/products/{product_id}')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['product']['id'] == product_id

def test_get_product_not_found(client):
    """Test getting non-existent product"""
    response = client.get('/api/products/non-existent-id')
    assert response.status_code == 404

def test_update_product(client, admin_token, sample_product_data):
    """Test updating product"""
    # Create product
    create_response = client.post('/api/products',
                                 data=json.dumps(sample_product_data),
                                 content_type='application/json',
                                 headers={'Authorization': f'Bearer {admin_token}'})
    product_id = json.loads(create_response.data)['product']['id']
    
    # Update product
    update_data = {'name': 'Updated Product Name', 'price': 39.99}
    response = client.put(f'/api/products/{product_id}',
                         data=json.dumps(update_data),
                         content_type='application/json',
                         headers={'Authorization': f'Bearer {admin_token}'})
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['product']['name'] == 'Updated Product Name'
    assert float(data['product']['price']) == 39.99

def test_delete_product(client, admin_token, sample_product_data):
    """Test deleting product"""
    # Create product
    create_response = client.post('/api/products',
                                 data=json.dumps(sample_product_data),
                                 content_type='application/json',
                                 headers={'Authorization': f'Bearer {admin_token}'})
    product_id = json.loads(create_response.data)['product']['id']
    
    # Delete product
    response = client.delete(f'/api/products/{product_id}',
                            headers={'Authorization': f'Bearer {admin_token}'})
    assert response.status_code == 200
    
    # Verify deletion
    get_response = client.get(f'/api/products/{product_id}')
    assert get_response.status_code == 404

def test_get_products_by_category(client, admin_token):
    """Test filtering products by category"""
    # Create products in different categories
    product1 = {'name': 'Product 1', 'price': 10, 'category': 'Electronics'}
    product2 = {'name': 'Product 2', 'price': 20, 'category': 'Books'}
    
    client.post('/api/products', data=json.dumps(product1),
               content_type='application/json',
               headers={'Authorization': f'Bearer {admin_token}'})
    client.post('/api/products', data=json.dumps(product2),
               content_type='application/json',
               headers={'Authorization': f'Bearer {admin_token}'})
    
    # Get Electronics category
    response = client.get('/api/products/category/Electronics')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['total'] == 1
    assert data['products'][0]['category'] == 'Electronics'

def test_pagination(client, admin_token):
    """Test product pagination"""
    # Create multiple products
    for i in range(5):
        product = {'name': f'Product {i}', 'price': 10 + i, 'category': 'Test'}
        client.post('/api/products', data=json.dumps(product),
                   content_type='application/json',
                   headers={'Authorization': f'Bearer {admin_token}'})
    
    # Test pagination
    response = client.get('/api/products?page=1&page_size=2')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert len(data['products']) == 2
    assert data['total'] == 5
    assert data['total_pages'] == 3

def test_product_stock_management():
    """Test product stock management methods"""
    product = Product(name='Test', price=10, category='Test', stock_quantity=5)
    
    assert product.is_available(3) == True
    assert product.is_available(10) == False
    
    assert product.reduce_stock(3) == True
    assert product.stock_quantity == 2
    
    assert product.reduce_stock(5) == False
    assert product.stock_quantity == 2

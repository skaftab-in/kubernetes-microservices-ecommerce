import pytest
import json
from app import app, db
from models import User

@pytest.fixture
def client():
    """Create test client"""
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client
        with app.app_context():
            db.drop_all()

@pytest.fixture
def sample_user_data():
    """Sample user data for testing"""
    return {
        'email': 'test@example.com',
        'password': 'testpassword123',
        'full_name': 'Test User'
    }

def test_health_check(client):
    """Test health check endpoint"""
    response = client.get('/health')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'healthy'
    assert data['service'] == 'user-service'

def test_signup_success(client, sample_user_data):
    """Test successful user signup"""
    response = client.post('/api/users/signup',
                          data=json.dumps(sample_user_data),
                          content_type='application/json')
    assert response.status_code == 201
    data = json.loads(response.data)
    assert data['message'] == 'User created successfully'
    assert data['user']['email'] == sample_user_data['email']

def test_signup_duplicate_email(client, sample_user_data):
    """Test signup with duplicate email"""
    # First signup
    client.post('/api/users/signup',
               data=json.dumps(sample_user_data),
               content_type='application/json')
    
    # Second signup with same email
    response = client.post('/api/users/signup',
                          data=json.dumps(sample_user_data),
                          content_type='application/json')
    assert response.status_code == 409
    data = json.loads(response.data)
    assert 'already registered' in data['error']

def test_signup_missing_fields(client):
    """Test signup with missing required fields"""
    incomplete_data = {'email': 'test@example.com'}
    response = client.post('/api/users/signup',
                          data=json.dumps(incomplete_data),
                          content_type='application/json')
    assert response.status_code == 400

def test_login_success(client, sample_user_data):
    """Test successful login"""
    # First create user
    client.post('/api/users/signup',
               data=json.dumps(sample_user_data),
               content_type='application/json')
    
    # Then login
    login_data = {
        'email': sample_user_data['email'],
        'password': sample_user_data['password']
    }
    response = client.post('/api/users/login',
                          data=json.dumps(login_data),
                          content_type='application/json')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'token' in data
    assert data['user']['email'] == sample_user_data['email']

def test_login_invalid_credentials(client, sample_user_data):
    """Test login with invalid credentials"""
    # Create user
    client.post('/api/users/signup',
               data=json.dumps(sample_user_data),
               content_type='application/json')
    
    # Try login with wrong password
    login_data = {
        'email': sample_user_data['email'],
        'password': 'wrongpassword'
    }
    response = client.post('/api/users/login',
                          data=json.dumps(login_data),
                          content_type='application/json')
    assert response.status_code == 401

def test_get_profile_with_token(client, sample_user_data):
    """Test getting profile with valid token"""
    # Create user and login
    client.post('/api/users/signup',
               data=json.dumps(sample_user_data),
               content_type='application/json')
    
    login_response = client.post('/api/users/login',
                                 data=json.dumps({
                                     'email': sample_user_data['email'],
                                     'password': sample_user_data['password']
                                 }),
                                 content_type='application/json')
    token = json.loads(login_response.data)['token']
    
    # Get profile
    response = client.get('/api/users/profile',
                         headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['user']['email'] == sample_user_data['email']

def test_get_profile_without_token(client):
    """Test getting profile without token"""
    response = client.get('/api/users/profile')
    assert response.status_code == 401

def test_update_profile(client, sample_user_data):
    """Test updating user profile"""
    # Create user and login
    client.post('/api/users/signup',
               data=json.dumps(sample_user_data),
               content_type='application/json')
    
    login_response = client.post('/api/users/login',
                                 data=json.dumps({
                                     'email': sample_user_data['email'],
                                     'password': sample_user_data['password']
                                 }),
                                 content_type='application/json')
    token = json.loads(login_response.data)['token']
    
    # Update profile
    update_data = {'full_name': 'Updated Name'}
    response = client.put('/api/users/profile',
                         data=json.dumps(update_data),
                         content_type='application/json',
                         headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['user']['full_name'] == 'Updated Name'

def test_password_hashing():
    """Test password hashing functionality"""
    user = User(email='test@example.com', password='testpass', full_name='Test')
    assert user.password_hash != 'testpass'
    assert user.check_password('testpass') == True
    assert user.check_password('wrongpass') == False

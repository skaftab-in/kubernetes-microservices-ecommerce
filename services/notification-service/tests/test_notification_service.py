import pytest
from unittest.mock import Mock, patch, MagicMock
from models import NotificationLog, init_db
from email_sender import EmailSender
from config import DevelopmentConfig

@pytest.fixture
def db_session():
    """Create in-memory database for testing"""
    session = init_db('sqlite:///:memory:')
    yield session
    session.close()

@pytest.fixture
def sample_order_data():
    """Sample order data for testing"""
    return {
        'order_id': 'order-123',
        'user_email': 'test@example.com',
        'total_amount': 99.99,
        'items': [
            {
                'product_name': 'Test Product',
                'quantity': 2,
                'price': 49.99,
                'subtotal': 99.98
            }
        ],
        'created_at': '2024-01-01T12:00:00'
    }

def test_notification_log_creation(db_session):
    """Test creating a notification log"""
    notification = NotificationLog(
        order_id='order-123',
        user_email='test@example.com'
    )
    
    db_session.add(notification)
    db_session.commit()
    
    assert notification.id is not None
    assert notification.order_id == 'order-123'
    assert notification.user_email == 'test@example.com'
    assert notification.status == 'pending'

def test_notification_mark_sent(db_session):
    """Test marking notification as sent"""
    notification = NotificationLog(
        order_id='order-123',
        user_email='test@example.com'
    )
    
    notification.mark_sent()
    
    assert notification.status == 'sent'
    assert notification.sent_at is not None

def test_notification_mark_failed(db_session):
    """Test marking notification as failed"""
    notification = NotificationLog(
        order_id='order-123',
        user_email='test@example.com'
    )
    
    error_msg = "SMTP connection failed"
    notification.mark_failed(error_msg)
    
    assert notification.status == 'failed'
    assert notification.error_message == error_msg
    assert notification.sent_at is not None

def test_notification_to_dict():
    """Test converting notification to dictionary"""
    notification = NotificationLog(
        order_id='order-123',
        user_email='test@example.com'
    )
    
    data = notification.to_dict()
    
    assert data['order_id'] == 'order-123'
    assert data['user_email'] == 'test@example.com'
    assert data['status'] == 'pending'

def test_email_sender_demo_mode(sample_order_data):
    """Test email sender in demo mode (console logging)"""
    config = DevelopmentConfig()
    config.SEND_REAL_EMAILS = False
    
    sender = EmailSender(config)
    
    result = sender.send_order_confirmation(
        'test@example.com',
        sample_order_data
    )
    
    assert result == True

def test_email_body_creation(sample_order_data):
    """Test email body generation"""
    config = DevelopmentConfig()
    sender = EmailSender(config)
    
    body = sender._create_order_email_body(sample_order_data)
    
    assert 'order-123' in body
    assert 'Test Product' in body
    assert '$99.99' in body

@patch('email_sender.smtplib.SMTP')
def test_email_sender_smtp_mode(mock_smtp, sample_order_data):
    """Test email sender with SMTP"""
    config = DevelopmentConfig()
    config.SEND_REAL_EMAILS = True
    config.SMTP_USER = 'test@example.com'
    config.SMTP_PASSWORD = 'password'
    
    # Mock SMTP server
    mock_server = MagicMock()
    mock_smtp.return_value.__enter__.return_value = mock_server
    
    sender = EmailSender(config)
    result = sender.send_order_confirmation(
        'recipient@example.com',
        sample_order_data
    )
    
    assert result == True
    mock_server.starttls.assert_called_once()
    mock_server.login.assert_called_once()

@patch('email_sender.smtplib.SMTP')
def test_email_sender_smtp_failure(mock_smtp, sample_order_data):
    """Test email sender SMTP failure"""
    config = DevelopmentConfig()
    config.SEND_REAL_EMAILS = True
    
    # Mock SMTP failure
    mock_smtp.side_effect = Exception("SMTP connection failed")
    
    sender = EmailSender(config)
    result = sender.send_order_confirmation(
        'recipient@example.com',
        sample_order_data
    )
    
    assert result == False

def test_consumer_message_processing(db_session, sample_order_data):
    """Test message processing logic"""
    import json
    
    # Create notification log
    notification = NotificationLog(
        order_id=sample_order_data['order_id'],
        user_email=sample_order_data['user_email']
    )
    
    db_session.add(notification)
    db_session.commit()
    
    # Verify notification was created
    saved_notification = db_session.query(NotificationLog).filter_by(
        order_id=sample_order_data['order_id']
    ).first()
    
    assert saved_notification is not None
    assert saved_notification.user_email == sample_order_data['user_email']

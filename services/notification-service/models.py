from sqlalchemy import create_engine, Column, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import uuid

Base = declarative_base()

class NotificationLog(Base):
    """Notification log model for tracking sent notifications"""
    __tablename__ = 'notification_logs'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    order_id = Column(String(36), nullable=False, index=True)
    user_email = Column(String(255), nullable=False)
    notification_type = Column(String(50), nullable=False, default='order_confirmation')
    status = Column(String(50), nullable=False, default='pending')
    sent_at = Column(DateTime)
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    def __init__(self, order_id, user_email, notification_type='order_confirmation'):
        self.order_id = order_id
        self.user_email = user_email
        self.notification_type = notification_type
        self.status = 'pending'
    
    def mark_sent(self):
        """Mark notification as sent"""
        self.status = 'sent'
        self.sent_at = datetime.utcnow()
    
    def mark_failed(self, error_message):
        """Mark notification as failed"""
        self.status = 'failed'
        self.error_message = error_message
        self.sent_at = datetime.utcnow()
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'order_id': self.order_id,
            'user_email': self.user_email,
            'notification_type': self.notification_type,
            'status': self.status,
            'sent_at': self.sent_at.isoformat() if self.sent_at else None,
            'error_message': self.error_message,
            'created_at': self.created_at.isoformat()
        }
    
    def __repr__(self):
        return f'<NotificationLog {self.id} - {self.status}>'

def init_db(database_uri):
    """Initialize database connection and create tables"""
    engine = create_engine(database_uri, echo=False)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    return Session()

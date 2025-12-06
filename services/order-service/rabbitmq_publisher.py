import pika
import json
import logging
from flask import current_app

logger = logging.getLogger(__name__)

class RabbitMQPublisher:
    """Publisher for sending messages to RabbitMQ"""
    
    def __init__(self):
        self.connection = None
        self.channel = None
    
    def connect(self):
        """Establish connection to RabbitMQ"""
        try:
            credentials = pika.PlainCredentials(
                current_app.config['RABBITMQ_USER'],
                current_app.config['RABBITMQ_PASSWORD']
            )
            
            parameters = pika.ConnectionParameters(
                host=current_app.config['RABBITMQ_HOST'],
                port=current_app.config['RABBITMQ_PORT'],
                credentials=credentials,
                heartbeat=600,
                blocked_connection_timeout=300
            )
            
            self.connection = pika.BlockingConnection(parameters)
            self.channel = self.connection.channel()
            
            # Declare queue (idempotent operation)
            queue_name = current_app.config['RABBITMQ_QUEUE']
            self.channel.queue_declare(queue=queue_name, durable=True)
            
            logger.info(f"Connected to RabbitMQ at {current_app.config['RABBITMQ_HOST']}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {str(e)}")
            return False
    
    def publish_order_notification(self, order_data, user_email):
        """
        Publish order notification to RabbitMQ
        
        Args:
            order_data: Order information dict
            user_email: User's email address
        """
        try:
            # Ensure connection is established
            if not self.connection or self.connection.is_closed:
                if not self.connect():
                    logger.error("Cannot publish: RabbitMQ connection failed")
                    return False
            
            # Prepare message
            message = {
                'order_id': order_data['id'],
                'user_email': user_email,
                'total_amount': order_data['total_amount'],
                'items': order_data['items'],
                'created_at': order_data['created_at']
            }
            
            # Publish message
            queue_name = current_app.config['RABBITMQ_QUEUE']
            self.channel.basic_publish(
                exchange='',
                routing_key=queue_name,
                body=json.dumps(message),
                properties=pika.BasicProperties(
                    delivery_mode=2,  # Make message persistent
                    content_type='application/json'
                )
            )
            
            logger.info(f"Published order notification for order {order_data['id']}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to publish order notification: {str(e)}")
            return False
    
    def close(self):
        """Close RabbitMQ connection"""
        try:
            if self.connection and not self.connection.is_closed:
                self.connection.close()
                logger.info("RabbitMQ connection closed")
        except Exception as e:
            logger.error(f"Error closing RabbitMQ connection: {str(e)}")

# Create singleton instance
rabbitmq_publisher = RabbitMQPublisher()

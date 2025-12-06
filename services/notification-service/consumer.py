import pika
import json
import logging
import signal
import sys
import os
from time import sleep

from config import config
from models import init_db, NotificationLog
from email_sender import EmailSender

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class NotificationConsumer:
    """RabbitMQ consumer for order notifications"""
    
    def __init__(self):
        # Load configuration
        env = os.getenv('FLASK_ENV', 'development')
        self.config = config[env]
        
        # Initialize database
        self.db_session = init_db(self.config.DATABASE_URI)
        logger.info("Database initialized")
        
        # Initialize email sender
        self.email_sender = EmailSender(self.config)
        
        # RabbitMQ connection
        self.connection = None
        self.channel = None
        self.should_stop = False
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.should_stop = True
        if self.connection and not self.connection.is_closed:
            self.connection.close()
        sys.exit(0)
    
    def connect_rabbitmq(self):
        """Connect to RabbitMQ with retry logic"""
        max_retries = 5
        retry_delay = 5
        
        for attempt in range(max_retries):
            try:
                credentials = pika.PlainCredentials(
                    self.config.RABBITMQ_USER,
                    self.config.RABBITMQ_PASSWORD
                )
                
                parameters = pika.ConnectionParameters(
                    host=self.config.RABBITMQ_HOST,
                    port=self.config.RABBITMQ_PORT,
                    credentials=credentials,
                    heartbeat=600,
                    blocked_connection_timeout=300
                )
                
                self.connection = pika.BlockingConnection(parameters)
                self.channel = self.connection.channel()
                
                # Declare queue (idempotent)
                self.channel.queue_declare(
                    queue=self.config.RABBITMQ_QUEUE,
                    durable=True
                )
                
                # Set QoS to process one message at a time
                self.channel.basic_qos(prefetch_count=1)
                
                logger.info(f"Connected to RabbitMQ at {self.config.RABBITMQ_HOST}")
                return True
                
            except Exception as e:
                logger.error(f"Failed to connect to RabbitMQ (attempt {attempt + 1}/{max_retries}): {str(e)}")
                if attempt < max_retries - 1:
                    logger.info(f"Retrying in {retry_delay} seconds...")
                    sleep(retry_delay)
                else:
                    logger.error("Max retries reached, giving up")
                    return False
    
    def process_message(self, ch, method, properties, body):
        """Process incoming notification message"""
        try:
            # Parse message
            message = json.loads(body.decode('utf-8'))
            logger.info(f"Received notification for order {message['order_id']}")
            
            # Create notification log
            notification = NotificationLog(
                order_id=message['order_id'],
                user_email=message['user_email'],
                notification_type='order_confirmation'
            )
            self.db_session.add(notification)
            self.db_session.commit()
            
            # Send email
            success = self.email_sender.send_order_confirmation(
                message['user_email'],
                message
            )
            
            # Update notification status
            if success:
                notification.mark_sent()
                logger.info(f"Notification sent successfully for order {message['order_id']}")
            else:
                notification.mark_failed("Failed to send email")
                logger.error(f"Failed to send notification for order {message['order_id']}")
            
            self.db_session.commit()
            
            # Acknowledge message
            ch.basic_ack(delivery_tag=method.delivery_tag)
            
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON message: {str(e)}")
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
            
        except Exception as e:
            logger.error(f"Error processing message: {str(e)}")
            # Requeue message for retry
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
            self.db_session.rollback()
    
    def start_consuming(self):
        """Start consuming messages from RabbitMQ"""
        if not self.connect_rabbitmq():
            logger.error("Failed to connect to RabbitMQ, exiting")
            sys.exit(1)
        
        logger.info(f"Waiting for messages on queue '{self.config.RABBITMQ_QUEUE}'...")
        logger.info("Press CTRL+C to exit")
        
        try:
            self.channel.basic_consume(
                queue=self.config.RABBITMQ_QUEUE,
                on_message_callback=self.process_message
            )
            
            self.channel.start_consuming()
            
        except KeyboardInterrupt:
            logger.info("Interrupted by user")
            self.stop_consuming()
            
        except Exception as e:
            logger.error(f"Error in consumer: {str(e)}")
            self.stop_consuming()
    
    def stop_consuming(self):
        """Stop consuming and cleanup"""
        logger.info("Stopping consumer...")
        
        if self.channel:
            self.channel.stop_consuming()
        
        if self.connection and not self.connection.is_closed:
            self.connection.close()
        
        if self.db_session:
            self.db_session.close()
        
        logger.info("Consumer stopped")

def main():
    """Main entry point"""
    logger.info("Starting Notification Service Consumer...")
    consumer = NotificationConsumer()
    consumer.start_consuming()

if __name__ == '__main__':
    main()

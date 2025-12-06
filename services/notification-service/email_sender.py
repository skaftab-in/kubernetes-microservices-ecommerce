import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import logging

logger = logging.getLogger(__name__)

class EmailSender:
    """Email sender for notifications"""
    
    def __init__(self, config):
        self.config = config
        self.smtp_host = config.SMTP_HOST
        self.smtp_port = config.SMTP_PORT
        self.smtp_user = config.SMTP_USER
        self.smtp_password = config.SMTP_PASSWORD
        self.email_from = config.EMAIL_FROM
        self.send_real_emails = config.SEND_REAL_EMAILS
    
    def send_order_confirmation(self, user_email, order_data):
        """
        Send order confirmation email
        
        Args:
            user_email: Recipient email address
            order_data: Order information dict
            
        Returns:
            bool: True if sent successfully, False otherwise
        """
        try:
            subject = f"Order Confirmation - Order #{order_data['order_id']}"
            
            # Create email body
            body = self._create_order_email_body(order_data)
            
            if self.send_real_emails:
                return self._send_smtp_email(user_email, subject, body)
            else:
                # For demo/development, just log to console
                logger.info("=" * 80)
                logger.info("📧 EMAIL NOTIFICATION (Demo Mode)")
                logger.info("=" * 80)
                logger.info(f"To: {user_email}")
                logger.info(f"Subject: {subject}")
                logger.info("-" * 80)
                logger.info(body)
                logger.info("=" * 80)
                return True
                
        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}")
            return False
    
    def _create_order_email_body(self, order_data):
        """Create email body for order confirmation"""
        items_text = "\n".join([
            f"  - {item['product_name']} x {item['quantity']} @ ${item['price']} = ${item['subtotal']}"
            for item in order_data['items']
        ])
        
        body = f"""
Dear Customer,

Thank you for your order! Your order has been confirmed.

Order Details:
--------------
Order ID: {order_data['order_id']}
Order Date: {order_data['created_at']}
Total Amount: ${order_data['total_amount']}

Items Ordered:
{items_text}

We will process your order shortly and send you another email when it ships.

Thank you for shopping with us!

Best regards,
The Microservices Team
"""
        return body
    
    def _send_smtp_email(self, to_email, subject, body):
        """Send email via SMTP"""
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.email_from
            msg['To'] = to_email
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Send email
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                if self.smtp_user and self.smtp_password:
                    server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            
            logger.info(f"Email sent successfully to {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"SMTP error: {str(e)}")
            return False

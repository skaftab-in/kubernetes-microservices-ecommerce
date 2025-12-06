from flask import Flask, request, jsonify
from flask_cors import CORS
from prometheus_flask_exporter import PrometheusMetrics
from datetime import datetime
from decimal import Decimal
import os
import logging

from config import config
from models import db, Order, OrderItem
from auth_middleware import token_required
from product_client import product_client
from rabbitmq_publisher import rabbitmq_publisher

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Load configuration
env = os.getenv('FLASK_ENV', 'development')
app.config.from_object(config[env])

# Initialize extensions
CORS(app, origins=app.config['CORS_ORIGINS'])
db.init_app(app)
metrics = PrometheusMetrics(app)

# Create tables
with app.app_context():
    db.create_all()
    # Initialize RabbitMQ connection
    rabbitmq_publisher.connect()

# Health check endpoint
@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for Kubernetes probes"""
    try:
        # Check database connection
        db.session.execute(db.text('SELECT 1'))
        return jsonify({
            'status': 'healthy',
            'service': 'order-service',
            'timestamp': datetime.utcnow().isoformat()
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'service': 'order-service',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 503

# Place order
@app.route('/api/orders', methods=['POST'])
@token_required
def create_order(user_id, user_email):
    """Create a new order"""
    try:
        data = request.get_json()
        
        # Validate required fields
        if 'items' not in data or not data['items']:
            return jsonify({'error': 'Order must contain at least one item'}), 400
        
        # Validate products and check availability
        success, result = product_client.validate_products(data['items'])
        
        if not success:
            return jsonify({'error': result}), 400
        
        products = result
        
        # Calculate total amount
        total_amount = Decimal('0.00')
        order_items_data = []
        
        for i, item in enumerate(data['items']):
            product = products[i]
            quantity = item['quantity']
            price = Decimal(str(product['price']))
            subtotal = price * quantity
            total_amount += subtotal
            
            order_items_data.append({
                'product_id': product['id'],
                'product_name': product['name'],
                'quantity': quantity,
                'price': price
            })
        
        # Create order
        order = Order(
            user_id=user_id,
            total_amount=total_amount,
            status='confirmed'
        )
        
        db.session.add(order)
        db.session.flush()  # Get order ID before committing
        
        # Create order items
        for item_data in order_items_data:
            order_item = OrderItem(
                order_id=order.id,
                **item_data
            )
            db.session.add(order_item)
        
        db.session.commit()
        
        # Publish notification to RabbitMQ
        order_dict = order.to_dict()
        rabbitmq_publisher.publish_order_notification(order_dict, user_email)
        
        logger.info(f"Order {order.id} created for user {user_id}")
        
        return jsonify({
            'message': 'Order created successfully',
            'order': order_dict
        }), 201
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating order: {str(e)}")
        return jsonify({'error': str(e)}), 500

# Get user's orders
@app.route('/api/orders', methods=['GET'])
@token_required
def get_user_orders(user_id, user_email):
    """Get all orders for the current user"""
    try:
        # Get pagination parameters
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        
        # Query user's orders
        pagination = Order.query.filter_by(user_id=user_id).order_by(
            Order.created_at.desc()
        ).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )
        
        return jsonify({
            'orders': [order.to_dict() for order in pagination.items],
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'total_pages': pagination.pages
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching orders: {str(e)}")
        return jsonify({'error': str(e)}), 500

# Get order by ID
@app.route('/api/orders/<order_id>', methods=['GET'])
@token_required
def get_order(order_id, user_id, user_email):
    """Get order details by ID"""
    try:
        order = Order.query.get(order_id)
        
        if not order:
            return jsonify({'error': 'Order not found'}), 404
        
        # Verify order belongs to user
        if order.user_id != user_id:
            return jsonify({'error': 'Unauthorized access to order'}), 403
        
        return jsonify({
            'order': order.to_dict()
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching order: {str(e)}")
        return jsonify({'error': str(e)}), 500

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Resource not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return jsonify({'error': 'Internal server error'}), 500

# Cleanup on shutdown
@app.teardown_appcontext
def shutdown_session(exception=None):
    db.session.remove()

if __name__ == '__main__':
    try:
        app.run(
            host=app.config['HOST'],
            port=app.config['PORT'],
            debug=app.config['DEBUG']
        )
    finally:
        rabbitmq_publisher.close()

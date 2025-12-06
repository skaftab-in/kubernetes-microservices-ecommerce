from flask import Flask, request, jsonify
from flask_cors import CORS
from prometheus_flask_exporter import PrometheusMetrics
from datetime import datetime
import os

from config import config
from models import db, Product
from auth_middleware import token_required, admin_required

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

# Health check endpoint
@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for Kubernetes probes"""
    try:
        # Check database connection
        db.session.execute(db.text('SELECT 1'))
        return jsonify({
            'status': 'healthy',
            'service': 'product-service',
            'timestamp': datetime.utcnow().isoformat()
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'service': 'product-service',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 503

# Get all products with pagination
@app.route('/api/products', methods=['GET'])
def get_products():
    """Get all products with pagination"""
    try:
        # Get pagination parameters
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', app.config['DEFAULT_PAGE_SIZE'], type=int)
        
        # Limit page size
        page_size = min(page_size, app.config['MAX_PAGE_SIZE'])
        
        # Get category filter if provided
        category = request.args.get('category', None)
        
        # Build query
        query = Product.query
        if category:
            query = query.filter_by(category=category)
        
        # Paginate
        pagination = query.order_by(Product.created_at.desc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )
        
        return jsonify({
            'products': [product.to_dict() for product in pagination.items],
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'total_pages': pagination.pages
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Get product by ID
@app.route('/api/products/<product_id>', methods=['GET'])
def get_product(product_id):
    """Get product details by ID"""
    try:
        product = Product.query.get(product_id)
        
        if not product:
            return jsonify({'error': 'Product not found'}), 404
        
        return jsonify({
            'product': product.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Get products by category
@app.route('/api/products/category/<category>', methods=['GET'])
def get_products_by_category(category):
    """Get products filtered by category"""
    try:
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', app.config['DEFAULT_PAGE_SIZE'], type=int)
        page_size = min(page_size, app.config['MAX_PAGE_SIZE'])
        
        pagination = Product.query.filter_by(category=category).order_by(
            Product.created_at.desc()
        ).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )
        
        return jsonify({
            'products': [product.to_dict() for product in pagination.items],
            'category': category,
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'total_pages': pagination.pages
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Create product (admin only)
@app.route('/api/products', methods=['POST'])
@admin_required
def create_product(user_id, user_email):
    """Create a new product (admin only)"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['name', 'price', 'category']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Validate price
        try:
            price = float(data['price'])
            if price < 0:
                return jsonify({'error': 'Price must be non-negative'}), 400
        except ValueError:
            return jsonify({'error': 'Invalid price format'}), 400
        
        # Create product
        product = Product(
            name=data['name'],
            price=price,
            category=data['category'],
            description=data.get('description'),
            stock_quantity=data.get('stock_quantity', 0)
        )
        
        db.session.add(product)
        db.session.commit()
        
        return jsonify({
            'message': 'Product created successfully',
            'product': product.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# Update product (admin only)
@app.route('/api/products/<product_id>', methods=['PUT'])
@admin_required
def update_product(product_id, user_id, user_email):
    """Update product details (admin only)"""
    try:
        product = Product.query.get(product_id)
        
        if not product:
            return jsonify({'error': 'Product not found'}), 404
        
        data = request.get_json()
        
        # Update allowed fields
        if 'name' in data:
            product.name = data['name']
        if 'description' in data:
            product.description = data['description']
        if 'price' in data:
            try:
                price = float(data['price'])
                if price < 0:
                    return jsonify({'error': 'Price must be non-negative'}), 400
                product.price = price
            except ValueError:
                return jsonify({'error': 'Invalid price format'}), 400
        if 'stock_quantity' in data:
            product.stock_quantity = data['stock_quantity']
        if 'category' in data:
            product.category = data['category']
        
        product.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'message': 'Product updated successfully',
            'product': product.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# Delete product (admin only)
@app.route('/api/products/<product_id>', methods=['DELETE'])
@admin_required
def delete_product(product_id, user_id, user_email):
    """Delete a product (admin only)"""
    try:
        product = Product.query.get(product_id)
        
        if not product:
            return jsonify({'error': 'Product not found'}), 404
        
        db.session.delete(product)
        db.session.commit()
        
        return jsonify({
            'message': 'Product deleted successfully'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Resource not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(
        host=app.config['HOST'],
        port=app.config['PORT'],
        debug=app.config['DEBUG']
    )

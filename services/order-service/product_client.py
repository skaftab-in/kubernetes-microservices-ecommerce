import requests
from flask import current_app
import logging

logger = logging.getLogger(__name__)

class ProductServiceClient:
    """Client for communicating with Product Service"""
    
    def __init__(self):
        self.base_url = None
    
    def _get_base_url(self):
        """Get Product Service base URL from config"""
        if not self.base_url:
            self.base_url = current_app.config['PRODUCT_SERVICE_URL']
        return self.base_url
    
    def get_product(self, product_id):
        """
        Get product details from Product Service
        
        Args:
            product_id: Product ID to fetch
            
        Returns:
            dict: Product data or None if not found
        """
        try:
            url = f"{self._get_base_url()}/api/products/{product_id}"
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                return response.json()['product']
            elif response.status_code == 404:
                logger.warning(f"Product {product_id} not found")
                return None
            else:
                logger.error(f"Error fetching product {product_id}: {response.status_code}")
                return None
                
        except requests.exceptions.Timeout:
            logger.error(f"Timeout fetching product {product_id}")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Error communicating with Product Service: {str(e)}")
            return None
    
    def validate_products(self, items):
        """
        Validate multiple products and check availability
        
        Args:
            items: List of dicts with 'product_id' and 'quantity'
            
        Returns:
            tuple: (success: bool, products: list or error_message: str)
        """
        products = []
        
        for item in items:
            product_id = item.get('product_id')
            quantity = item.get('quantity', 1)
            
            # Fetch product details
            product = self.get_product(product_id)
            
            if not product:
                return False, f"Product {product_id} not found"
            
            # Check stock availability
            if product['stock_quantity'] < quantity:
                return False, f"Insufficient stock for product {product['name']}. Available: {product['stock_quantity']}, Requested: {quantity}"
            
            products.append(product)
        
        return True, products

# Create singleton instance
product_client = ProductServiceClient()

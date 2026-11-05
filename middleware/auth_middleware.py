"""
Authentication and Authorization Middleware for GovForm Assistant.
Provides decorators and middleware classes for securing API endpoints.
"""

import time
import logging
import functools
from functools import wraps
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Callable, Union
from flask import request, jsonify, g, current_app, session, make_response
from flask_jwt_extended import (
    verify_jwt_in_request,
    get_jwt_identity,
    get_jwt,
    create_access_token,
    create_refresh_token
)
import jwt
from collections import defaultdict
import hashlib
import json

from config import Config
from utils.security import SecurityUtils
from utils.logger import app_logger, security_logger, audit_logger
from utils.helpers import Helpers

logger = logging.getLogger(__name__)

class AuthMiddleware:
    """Authentication middleware class for handling user authentication."""
    
    def __init__(self, app=None):
        """
        Initialize authentication middleware.
        
        Args:
            app: Flask application instance
        """
        self.app = app
        self.rate_limit_cache = defaultdict(list)
        self.rate_limit_window = 3600  # 1 hour
        self.max_requests = 100  # Max requests per window
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """
        Initialize middleware with Flask app.
        
        Args:
            app: Flask application instance
        """
        app.before_request(self.before_request)
        app.after_request(self.after_request)
        app.teardown_request(self.teardown_request)
        
        # Register error handlers
        app.register_error_handler(401, self.handle_unauthorized)
        app.register_error_handler(403, self.handle_forbidden)
        app.register_error_handler(404, self.handle_not_found)
        app.register_error_handler(429, self.handle_too_many_requests)
        app.register_error_handler(500, self.handle_internal_error)
    
    def before_request(self):
        """Execute before each request."""
        # Store request start time
        g.start_time = time.time()
        
        # Store request ID
        g.request_id = Helpers.generate_unique_id('REQ')
        
        # Log request
        self.log_request()
        
        # Check rate limit
        if not self.check_rate_limit():
            return self.handle_too_many_requests(None)
        
        # Add security headers
        self.add_security_headers()
    
    def after_request(self, response):
        """Execute after each request."""
        # Calculate request duration
        if hasattr(g, 'start_time'):
            duration = time.time() - g.start_time
            response.headers['X-Request-Duration'] = f'{duration:.3f}s'
        
        # Add request ID
        if hasattr(g, 'request_id'):
            response.headers['X-Request-ID'] = g.request_id
        
        # Log response
        self.log_response(response)
        
        return response
    
    def teardown_request(self, exception=None):
        """Execute after request is completed."""
        if exception:
            logger.error(f"Request failed with exception: {str(exception)}")
    
    def log_request(self):
        """Log incoming request details."""
        logger.info(
            f"Request: {request.method} {request.path} | "
            f"IP: {Helpers.get_client_ip(request)} | "
            f"User-Agent: {request.user_agent.string[:100]}"
        )
        
        # Log security events for sensitive endpoints
        if self.is_sensitive_endpoint(request.path):
            security_logger.info(
                f"Security event: Request to sensitive endpoint {request.path} | "
                f"IP: {Helpers.get_client_ip(request)}"
            )
    
    def log_response(self, response):
        """Log response details."""
        logger.info(
            f"Response: {response.status_code} | "
            f"Request ID: {getattr(g, 'request_id', 'N/A')} | "
            f"Duration: {getattr(g, 'start_time', 0) and time.time() - g.start_time:.3f}s"
        )
    
    def is_sensitive_endpoint(self, path: str) -> bool:
        """
        Check if endpoint is sensitive.
        
        Args:
            path: Request path
            
        Returns:
            bool: True if sensitive
        """
        sensitive_paths = [
            '/api/auth/',
            '/api/admin/',
            '/api/applications/',
            '/api/chatbot/'
        ]
        return any(sensitive in path for sensitive in sensitive_paths)
    
    def check_rate_limit(self) -> bool:
        """
        Check rate limit for current request.
        
        Returns:
            bool: True if within limit
        """
        client_ip = Helpers.get_client_ip(request)
        current_time = time.time()
        
        # Clean old entries
        self.rate_limit_cache[client_ip] = [
            timestamp for timestamp in self.rate_limit_cache[client_ip]
            if current_time - timestamp < self.rate_limit_window
        ]
        
        # Check if within limit
        if len(self.rate_limit_cache[client_ip]) >= self.max_requests:
            logger.warning(f"Rate limit exceeded for IP: {client_ip}")
            return False
        
        # Add current request timestamp
        self.rate_limit_cache[client_ip].append(current_time)
        return True
    
    def add_security_headers(self):
        """Add security headers to response."""
        response = make_response()
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        response.headers['Content-Security-Policy'] = "default-src 'self'"
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    
    def handle_unauthorized(self, error):
        """Handle 401 Unauthorized error."""
        return jsonify({
            'error': 'Unauthorized',
            'message': 'Authentication required',
            'request_id': getattr(g, 'request_id', None)
        }), 401
    
    def handle_forbidden(self, error):
        """Handle 403 Forbidden error."""
        return jsonify({
            'error': 'Forbidden',
            'message': 'You do not have permission to access this resource',
            'request_id': getattr(g, 'request_id', None)
        }), 403
    
    def handle_not_found(self, error):
        """Handle 404 Not Found error."""
        return jsonify({
            'error': 'Not Found',
            'message': 'The requested resource was not found',
            'request_id': getattr(g, 'request_id', None)
        }), 404
    
    def handle_too_many_requests(self, error):
        """Handle 429 Too Many Requests error."""
        return jsonify({
            'error': 'Too Many Requests',
            'message': 'Rate limit exceeded. Please try again later',
            'request_id': getattr(g, 'request_id', None)
        }), 429
    
    def handle_internal_error(self, error):
        """Handle 500 Internal Server Error."""
        logger.error(f"Internal server error: {str(error)}")
        return jsonify({
            'error': 'Internal Server Error',
            'message': 'An unexpected error occurred',
            'request_id': getattr(g, 'request_id', None)
        }), 500


class AdminRequiredMiddleware:
    """Middleware for admin-only endpoints."""
    
    def __init__(self):
        self.admin_roles = ['super_admin', 'admin', 'moderator']
    
    def __call__(self, func):
        """
        Decorator to require admin authentication.
        
        Args:
            func: Function to decorate
            
        Returns:
            Callable: Decorated function
        """
        @wraps(func)
        def decorated_function(*args, **kwargs):
            # Verify JWT token
            verify_jwt_in_request()
            
            # Get user identity
            user_id = get_jwt_identity()
            
            # Check if user is admin
            from models.user import Admin
            admin = Admin.query.get(user_id)
            
            if not admin:
                return jsonify({
                    'error': 'Forbidden',
                    'message': 'Admin access required'
                }), 403
            
            if not admin.is_active:
                return jsonify({
                    'error': 'Forbidden',
                    'message': 'Admin account is deactivated'
                }), 403
            
            if admin.role not in self.admin_roles:
                return jsonify({
                    'error': 'Forbidden',
                    'message': 'Insufficient admin privileges'
                }), 403
            
            # Store admin in request context
            g.current_admin = admin
            
            # Log admin access
            audit_logger.info(
                f"Admin access: {admin.username} | "
                f"Endpoint: {request.method} {request.path} | "
                f"IP: {Helpers.get_client_ip(request)}"
            )
            
            return func(*args, **kwargs)
        
        return decorated_function


# Middleware Decorators

def token_required(f):
    """
    Decorator to require valid JWT token.
    
    Args:
        f: Function to decorate
        
    Returns:
        Callable: Decorated function
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            # Verify JWT token
            verify_jwt_in_request()
            
            # Get user identity
            user_id = get_jwt_identity()
            
            # Check if user exists
            from models.user import User
            user = User.query.get(user_id)
            
            if not user:
                return jsonify({
                    'error': 'Unauthorized',
                    'message': 'User not found'
                }), 401
            
            if not user.is_active:
                return jsonify({
                    'error': 'Forbidden',
                    'message': 'Account is deactivated'
                }), 403
            
            # Store user in request context
            g.current_user = user
            
            return f(*args, **kwargs)
        except Exception as e:
            logger.error(f"Authentication error: {str(e)}")
            return jsonify({
                'error': 'Unauthorized',
                'message': 'Invalid or expired token'
            }), 401
    
    return decorated_function


def admin_required(f):
    """
    Decorator to require admin authentication.
    
    Args:
        f: Function to decorate
        
    Returns:
        Callable: Decorated function
    """
    admin_middleware = AdminRequiredMiddleware()
    return admin_middleware(f)


def rate_limiter(max_requests: int = 100, window_seconds: int = 3600):
    """
    Rate limiting decorator.
    
    Args:
        max_requests: Maximum requests per window
        window_seconds: Time window in seconds
        
    Returns:
        Callable: Decorator
    """
    def decorator(f):
        requests_cache = defaultdict(list)
        
        @wraps(f)
        def wrapped(*args, **kwargs):
            client_ip = Helpers.get_client_ip(request)
            current_time = time.time()
            
            # Clean old requests
            requests_cache[client_ip] = [
                timestamp for timestamp in requests_cache[client_ip]
                if current_time - timestamp < window_seconds
            ]
            
            # Check rate limit
            if len(requests_cache[client_ip]) >= max_requests:
                logger.warning(f"Rate limit exceeded for IP: {client_ip}")
                return jsonify({
                    'error': 'Too Many Requests',
                    'message': f'Rate limit exceeded. Maximum {max_requests} requests per {window_seconds} seconds.'
                }), 429
            
            # Add current request
            requests_cache[client_ip].append(current_time)
            
            return f(*args, **kwargs)
        
        return wrapped
    
    return decorator


def request_logger(f):
    """
    Request logging decorator.
    
    Args:
        f: Function to decorate
        
    Returns:
        Callable: Decorated function
    """
    @wraps(f)
    def wrapped(*args, **kwargs):
        start_time = time.time()
        request_id = Helpers.generate_unique_id('REQ')
        
        logger.info(
            f"Request started | ID: {request_id} | "
            f"Method: {request.method} | Path: {request.path}"
        )
        
        try:
            response = f(*args, **kwargs)
            duration = time.time() - start_time
            
            logger.info(
                f"Request completed | ID: {request_id} | "
                f"Duration: {duration:.3f}s | Status: {response.status_code}"
            )
            
            return response
        except Exception as e:
            duration = time.time() - start_time
            logger.error(
                f"Request failed | ID: {request_id} | "
                f"Duration: {duration:.3f}s | Error: {str(e)}"
            )
            raise
    
    return wrapped


def error_handler(f):
    """
    Error handling decorator.
    
    Args:
        f: Function to decorate
        
    Returns:
        Callable: Decorated function
    """
    @wraps(f)
    def wrapped(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except ValueError as e:
            return jsonify({
                'error': 'Bad Request',
                'message': str(e)
            }), 400
        except KeyError as e:
            return jsonify({
                'error': 'Bad Request',
                'message': f'Missing required field: {str(e)}'
            }), 400
        except PermissionError as e:
            return jsonify({
                'error': 'Forbidden',
                'message': str(e)
            }), 403
        except FileNotFoundError as e:
            return jsonify({
                'error': 'Not Found',
                'message': str(e)
            }), 404
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            return jsonify({
                'error': 'Internal Server Error',
                'message': 'An unexpected error occurred'
            }), 500
    
    return wrapped


def cors_handler(f):
    """
    CORS handling decorator.
    
    Args:
        f: Function to decorate
        
    Returns:
        Callable: Decorated function
    """
    @wraps(f)
    def wrapped(*args, **kwargs):
        # Handle preflight requests
        if request.method == 'OPTIONS':
            response = make_response()
            response.headers['Access-Control-Allow-Origin'] = '*'
            response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
            response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
            response.headers['Access-Control-Max-Age'] = '3600'
            return response
        
        # Process actual request
        response = make_response(f(*args, **kwargs))
        response.headers['Access-Control-Allow-Origin'] = '*'
        return response
    
    return wrapped


def security_headers(f):
    """
    Security headers decorator.
    
    Args:
        f: Function to decorate
        
    Returns:
        Callable: Decorated function
    """
    @wraps(f)
    def wrapped(*args, **kwargs):
        response = make_response(f(*args, **kwargs))
        
        # Add security headers
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        response.headers['Content-Security-Policy'] = "default-src 'self'"
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        return response
    
    return wrapped


def validate_json(f):
    """
    JSON validation decorator.
    
    Args:
        f: Function to decorate
        
    Returns:
        Callable: Decorated function
    """
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not request.is_json:
            return jsonify({
                'error': 'Bad Request',
                'message': 'Content-Type must be application/json'
            }), 400
        
        try:
            data = request.get_json()
            if data is None:
                raise ValueError('Invalid JSON data')
        except Exception as e:
            return jsonify({
                'error': 'Bad Request',
                'message': f'Invalid JSON: {str(e)}'
            }), 400
        
        # Store parsed data in request context
        g.json_data = data
        return f(*args, **kwargs)
    
    return wrapped


def validate_content_type(content_type: str = 'application/json'):
    """
    Content-Type validation decorator.
    
    Args:
        content_type: Expected content type
        
    Returns:
        Callable: Decorator
    """
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if request.content_type != content_type:
                return jsonify({
                    'error': 'Unsupported Media Type',
                    'message': f'Content-Type must be {content_type}'
                }), 415
            return f(*args, **kwargs)
        return wrapped
    return decorator


def sanitize_request_data(f):
    """
    Request data sanitization decorator.
    
    Args:
        f: Function to decorate
        
    Returns:
        Callable: Decorated function
    """
    @wraps(f)
    def wrapped(*args, **kwargs):
        # Sanitize JSON data
        if request.is_json:
            data = request.get_json()
            if data:
                sanitized_data = SecurityUtils.sanitize_input(data)
                g.sanitized_data = sanitized_data
        
        # Sanitize form data
        if request.form:
            sanitized_form = {
                k: SecurityUtils.sanitize_input(v)
                for k, v in request.form.items()
            }
            g.sanitized_form = sanitized_form
        
        # Sanitize query parameters
        if request.args:
            sanitized_args = {
                k: SecurityUtils.sanitize_input(v)
                for k, v in request.args.items()
            }
            g.sanitized_args = sanitized_args
        
        return f(*args, **kwargs)
    
    return wrapped


def track_user_activity(f):
    """
    User activity tracking decorator.
    
    Args:
        f: Function to decorate
        
    Returns:
        Callable: Decorated function
    """
    @wraps(f)
    def wrapped(*args, **kwargs):
        # Get user identity if available
        user_id = None
        try:
            user_id = get_jwt_identity()
        except:
            pass
        
        # Track activity
        activity_data = {
            'user_id': user_id,
            'endpoint': request.path,
            'method': request.method,
            'ip_address': Helpers.get_client_ip(request),
            'user_agent': request.user_agent.string,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # Log activity
        audit_logger.info(json.dumps(activity_data))
        
        return f(*args, **kwargs)
    
    return wrapped


def cache_control(max_age: int = 3600):
    """
    Cache control decorator.
    
    Args:
        max_age: Cache max age in seconds
        
    Returns:
        Callable: Decorator
    """
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            response = make_response(f(*args, **kwargs))
            response.headers['Cache-Control'] = f'public, max-age={max_age}'
            return response
        return wrapped
    return decorator


def request_timeout(timeout_seconds: int = 30):
    """
    Request timeout decorator using signals.
    
    Args:
        timeout_seconds: Timeout in seconds
        
    Returns:
        Callable: Decorator
    """
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            import signal
            
            def timeout_handler(signum, frame):
                raise TimeoutError(f'Request timed out after {timeout_seconds} seconds')
            
            # Set timeout
            old_handler = signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(timeout_seconds)
            
            try:
                result = f(*args, **kwargs)
            finally:
                # Reset alarm
                signal.alarm(0)
                signal.signal(signal.SIGALRM, old_handler)
            
            return result
        
        return wrapped
    return decorator


# Additional utility decorators

def require_permission(permission: str):
    """
    Permission-based access control decorator.
    
    Args:
        permission: Required permission
        
    Returns:
        Callable: Decorator
    """
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            verify_jwt_in_request()
            
            # Get user from database
            from models.user import User
            user_id = get_jwt_identity()
            user = User.query.get(user_id)
            
            if not user:
                return jsonify({
                    'error': 'Unauthorized',
                    'message': 'User not found'
                }), 401
            
            # Check if user has permission
            # This is a placeholder - implement actual permission checking
            if not hasattr(user, 'permissions'):
                return jsonify({
                    'error': 'Forbidden',
                    'message': f'Permission "{permission}" required'
                }), 403
            
            return f(*args, **kwargs)
        
        return wrapped
    return decorator


def audit_log(action: str):
    """
    Audit logging decorator.
    
    Args:
        action: Action to log
        
    Returns:
        Callable: Decorator
    """
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            # Get user identity
            user_id = None
            try:
                user_id = get_jwt_identity()
            except:
                pass
            
            # Log before action
            audit_logger.info(
                f"Action: {action} | "
                f"User: {user_id} | "
                f"Endpoint: {request.method} {request.path} | "
                f"Timestamp: {datetime.utcnow().isoformat()}"
            )
            
            # Execute function
            result = f(*args, **kwargs)
            
            # Log after action
            audit_logger.info(
                f"Action completed: {action} | "
                f"User: {user_id} | "
                f"Status: {getattr(result, 'status_code', 'N/A')}"
            )
            
            return result
        
        return wrapped
    return decorator


# Configuration for middleware
class MiddlewareConfig:
    """Middleware configuration."""
    
    # Rate limiting
    RATE_LIMIT_ENABLED = True
    DEFAULT_RATE_LIMIT = 100
    DEFAULT_RATE_WINDOW = 3600
    
    # Security
    SECURITY_HEADERS_ENABLED = True
    CORS_ENABLED = True
    CORS_ORIGINS = ['*']
    
    # Logging
    REQUEST_LOGGING_ENABLED = True
    AUDIT_LOGGING_ENABLED = True
    
    # Validation
    JSON_VALIDATION_ENABLED = True
    INPUT_SANITIZATION_ENABLED = True


# Create middleware instances
auth_middleware = AuthMiddleware()
admin_middleware = AdminRequiredMiddleware()

# Export middleware configuration
middleware_config = MiddlewareConfig()

# Utility function to initialize middleware
def init_middleware(app):
    """
    Initialize all middleware for Flask application.
    
    Args:
        app: Flask application instance
    """
    # Initialize auth middleware
    auth_middleware.init_app(app)
    
    # Register middleware hooks
    if middleware_config.SECURITY_HEADERS_ENABLED:
        app.after_request(add_security_headers)
    
    if middleware_config.CORS_ENABLED:
        app.after_request(add_cors_headers)
    
    logger.info("Middleware initialized successfully")


def add_security_headers(response):
    """Add security headers to response."""
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    return response


def add_cors_headers(response):
    """Add CORS headers to response."""
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    return response
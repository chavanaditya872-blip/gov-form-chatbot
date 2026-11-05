"""
Middleware package for GovForm Assistant application.
Contains authentication, authorization, and request processing middleware.
"""

from .auth_middleware import (
    AuthMiddleware,
    AdminRequiredMiddleware,
    token_required,
    admin_required,
    rate_limiter,
    request_logger,
    error_handler,
    cors_handler,
    security_headers,
    validate_json,
    validate_content_type,
    sanitize_request_data,
    track_user_activity,
    cache_control,
    request_timeout
)

__all__ = [
    'AuthMiddleware',
    'AdminRequiredMiddleware',
    'token_required',
    'admin_required',
    'rate_limiter',
    'request_logger',
    'error_handler',
    'cors_handler',
    'security_headers',
    'validate_json',
    'validate_content_type',
    'sanitize_request_data',
    'track_user_activity',
    'cache_control',
    'request_timeout'
]

__version__ = '1.0.0'
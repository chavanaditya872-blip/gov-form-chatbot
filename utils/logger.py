"""
Logging configuration for GovForm Assistant application.
Sets up application, security, and audit loggers with rotating file handlers.
"""

import os
import logging
import logging.handlers
from datetime import datetime
from pathlib import Path
import json
from typing import Optional, Dict, Any

class LoggerSetup:
    """Logger setup and configuration class."""
    
    # Log format strings
    DETAILED_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(funcName)s() - %(message)s'
    SIMPLE_FORMAT = '%(asctime)s - %(levelname)s - %(message)s'
    JSON_FORMAT = '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "message": "%(message)s"}'
    
    def __init__(self, log_dir: str = 'logs'):
        """
        Initialize logger setup.
        
        Args:
            log_dir: Directory for log files
        """
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        # Create subdirectories
        self.app_log_dir = self.log_dir / 'application'
        self.security_log_dir = self.log_dir / 'security'
        self.audit_log_dir = self.log_dir / 'audit'
        
        for dir_path in [self.app_log_dir, self.security_log_dir, self.audit_log_dir]:
            dir_path.mkdir(exist_ok=True)
        
        self._configure_loggers()
    
    def _configure_loggers(self):
        """Configure all loggers."""
        self._configure_app_logger()
        self._configure_security_logger()
        self._configure_audit_logger()
    
    def _configure_app_logger(self):
        """Configure application logger."""
        logger = logging.getLogger('app')
        logger.setLevel(logging.INFO)
        
        # File handler with rotation
        file_handler = logging.handlers.RotatingFileHandler(
            self.app_log_dir / 'app.log',
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=30
        )
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(logging.Formatter(self.DETAILED_FORMAT))
        
        # Error file handler
        error_handler = logging.handlers.RotatingFileHandler(
            self.app_log_dir / 'error.log',
            maxBytes=10 * 1024 * 1024,
            backupCount=30
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(logging.Formatter(self.DETAILED_FORMAT))
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(logging.Formatter(self.SIMPLE_FORMAT))
        
        logger.addHandler(file_handler)
        logger.addHandler(error_handler)
        logger.addHandler(console_handler)
    
    def _configure_security_logger(self):
        """Configure security logger."""
        logger = logging.getLogger('security')
        logger.setLevel(logging.INFO)
        
        # Security file handler
        file_handler = logging.handlers.RotatingFileHandler(
            self.security_log_dir / 'security.log',
            maxBytes=10 * 1024 * 1024,
            backupCount=30
        )
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(logging.Formatter(self.DETAILED_FORMAT))
        
        logger.addHandler(file_handler)
    
    def _configure_audit_logger(self):
        """Configure audit logger."""
        logger = logging.getLogger('audit')
        logger.setLevel(logging.INFO)
        
        # Audit file handler
        file_handler = logging.handlers.RotatingFileHandler(
            self.audit_log_dir / 'audit.log',
            maxBytes=10 * 1024 * 1024,
            backupCount=30
        )
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(logging.Formatter(self.JSON_FORMAT))
        
        logger.addHandler(file_handler)
    
    @staticmethod
    def log_app_info(message: str, **kwargs):
        """Log application info message."""
        logger = logging.getLogger('app')
        extra = json.dumps(kwargs) if kwargs else ''
        logger.info(f"{message} {extra}")
    
    @staticmethod
    def log_app_error(message: str, exception: Optional[Exception] = None, **kwargs):
        """Log application error message."""
        logger = logging.getLogger('app')
        if exception:
            logger.error(f"{message} - Exception: {str(exception)}")
        else:
            logger.error(message)
    
    @staticmethod
    def log_security_event(event_type: str, user_id: Optional[int] = None, **kwargs):
        """Log security event."""
        logger = logging.getLogger('security')
        event_data = {
            'event_type': event_type,
            'user_id': user_id,
            'timestamp': datetime.utcnow().isoformat(),
            **kwargs
        }
        logger.info(json.dumps(event_data))
    
    @staticmethod
    def log_audit(action: str, user_id: Optional[int] = None, 
                  entity_type: Optional[str] = None, entity_id: Optional[int] = None,
                  old_value: Optional[Dict] = None, new_value: Optional[Dict] = None):
        """Log audit trail entry."""
        logger = logging.getLogger('audit')
        audit_data = {
            'action': action,
            'user_id': user_id,
            'entity_type': entity_type,
            'entity_id': entity_id,
            'old_value': old_value,
            'new_value': new_value,
            'timestamp': datetime.utcnow().isoformat()
        }
        logger.info(json.dumps(audit_data))

# Initialize loggers
logger_setup = LoggerSetup()

# Create logger instances
app_logger = logging.getLogger('app')
security_logger = logging.getLogger('security')
audit_logger = logging.getLogger('audit')

# Decorator for logging function calls
def log_function_call(func):
    """Decorator to log function calls."""
    def wrapper(*args, **kwargs):
        app_logger.debug(f"Calling {func.__name__} with args={args}, kwargs={kwargs}")
        try:
            result = func(*args, **kwargs)
            app_logger.debug(f"{func.__name__} completed successfully")
            return result
        except Exception as e:
            app_logger.error(f"{func.__name__} failed with error: {str(e)}")
            raise
    return wrapper

# Decorator for logging security events
def log_security_event(event_type: str):
    """Decorator to log security events."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            security_logger.info(f"Security event: {event_type} - Function: {func.__name__}")
            return func(*args, **kwargs)
        return wrapper
    return decorator
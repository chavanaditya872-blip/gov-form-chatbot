"""
Security utilities for GovForm Assistant application.
Handles encryption, password hashing, token generation, and data protection.
"""

import os
import re
import hashlib
import secrets
import base64
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Union
from functools import wraps
from flask import request, jsonify, session
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
import bcrypt
import jwt
from config import Config

logger = logging.getLogger(__name__)

class SecurityUtils:
    """Security utility class for handling encryption, hashing, and tokens."""
    
    # Sensitive data patterns for masking
    SENSITIVE_PATTERNS = {
        'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        'phone': r'\b\d{10}\b',
        'aadhaar': r'\b\d{12}\b',
        'pan': r'\b[A-Z]{5}[0-9]{4}[A-Z]{1}\b',
        'credit_card': r'\b\d{13,16}\b',
        'pincode': r'\b\d{6}\b',
        'password': r'password["\']?\s*[:=]\s*["\']?[^"\'\s]+'
    }
    
    @staticmethod
    def hash_password(password: str) -> str:
        """
        Hash password using bcrypt.
        
        Args:
            password: Plain text password
            
        Returns:
            str: Hashed password
        """
        try:
            # Generate salt and hash
            salt = bcrypt.gensalt(rounds=12)
            hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
            return hashed.decode('utf-8')
        except Exception as e:
            logger.error(f"Password hashing error: {str(e)}")
            raise
    
    @staticmethod
    def verify_password(password: str, hashed_password: str) -> bool:
        """
        Verify password against hash.
        
        Args:
            password: Plain text password
            hashed_password: Hashed password
            
        Returns:
            bool: True if password matches
        """
        try:
            return bcrypt.checkpw(
                password.encode('utf-8'),
                hashed_password.encode('utf-8')
            )
        except Exception as e:
            logger.error(f"Password verification error: {str(e)}")
            return False
    
    @staticmethod
    def generate_encryption_key(password: str, salt: Optional[bytes] = None) -> bytes:
        """
        Generate encryption key using PBKDF2.
        
        Args:
            password: Password to derive key from
            salt: Salt for key derivation
            
        Returns:
            bytes: Encryption key
        """
        if salt is None:
            salt = os.urandom(16)
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend()
        )
        
        return kdf.derive(password.encode('utf-8'))
    
    @staticmethod
    def encrypt_data(data: Union[str, bytes], key: bytes) -> str:
        """
        Encrypt data using Fernet symmetric encryption.
        
        Args:
            data: Data to encrypt
            key: Encryption key
            
        Returns:
            str: Encrypted data as base64 string
        """
        try:
            if isinstance(data, str):
                data = data.encode('utf-8')
            
            f = Fernet(base64.urlsafe_b64encode(key[:32]))
            encrypted = f.encrypt(data)
            return base64.b64encode(encrypted).decode('utf-8')
        except Exception as e:
            logger.error(f"Data encryption error: {str(e)}")
            raise
    
    @staticmethod
    def decrypt_data(encrypted_data: str, key: bytes) -> str:
        """
        Decrypt data using Fernet symmetric encryption.
        
        Args:
            encrypted_data: Encrypted data
            key: Encryption key
            
        Returns:
            str: Decrypted data
        """
        try:
            encrypted_bytes = base64.b64decode(encrypted_data.encode('utf-8'))
            f = Fernet(base64.urlsafe_b64encode(key[:32]))
            decrypted = f.decrypt(encrypted_bytes)
            return decrypted.decode('utf-8')
        except Exception as e:
            logger.error(f"Data decryption error: {str(e)}")
            raise
    
    @staticmethod
    def generate_token(user_id: int, expires_in: int = 3600) -> str:
        """
        Generate JWT token.
        
        Args:
            user_id: User ID
            expires_in: Token expiration in seconds
            
        Returns:
            str: JWT token
        """
        try:
            payload = {
                'user_id': user_id,
                'exp': datetime.utcnow() + timedelta(seconds=expires_in),
                'iat': datetime.utcnow(),
                'jti': secrets.token_hex(16)
            }
            
            token = jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm='HS256')
            return token
        except Exception as e:
            logger.error(f"Token generation error: {str(e)}")
            raise
    
    @staticmethod
    def verify_token(token: str) -> Optional[Dict]:
        """
        Verify JWT token.
        
        Args:
            token: JWT token
            
        Returns:
            Optional[Dict]: Token payload if valid
        """
        try:
            payload = jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=['HS256'])
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("Token has expired")
            return None
        except jwt.InvalidTokenError:
            logger.warning("Invalid token")
            return None
    
    @staticmethod
    def generate_random_token(length: int = 32) -> str:
        """
        Generate random token.
        
        Args:
            length: Token length
            
        Returns:
            str: Random token
        """
        return secrets.token_urlsafe(length)
    
    @staticmethod
    def mask_sensitive_data(data: Union[str, Dict]) -> Union[str, Dict]:
        """
        Mask sensitive data in string or dictionary.
        
        Args:
            data: Data to mask
            
        Returns:
            Union[str, Dict]: Masked data
        """
        def mask_value(value: str) -> str:
            """Mask a single value."""
            if not value or len(value) < 4:
                return '*' * len(value) if value else ''
            
            # Keep first and last characters, mask middle
            if '@' in value:  # Email
                parts = value.split('@')
                username = parts[0]
                domain = parts[1]
                if len(username) > 2:
                    masked_username = username[0] + '*' * (len(username) - 2) + username[-1]
                else:
                    masked_username = username[0] + '*'
                return f"{masked_username}@{domain}"
            else:
                # General masking
                visible_chars = min(2, len(value) // 4)
                return value[:visible_chars] + '*' * (len(value) - 2 * visible_chars) + value[-visible_chars:]
        
        if isinstance(data, dict):
            masked_dict = {}
            sensitive_keys = ['password', 'aadhaar', 'pan', 'credit_card', 'cvv', 'otp', 'token']
            
            for key, value in data.items():
                if any(sensitive_key in key.lower() for sensitive_key in sensitive_keys):
                    masked_dict[key] = '***MASKED***'
                elif isinstance(value, (dict, list)):
                    masked_dict[key] = SecurityUtils.mask_sensitive_data(value)
                elif isinstance(value, str):
                    masked_dict[key] = mask_value(value)
                else:
                    masked_dict[key] = value
            
            return masked_dict
        elif isinstance(data, str):
            return mask_value(data)
        else:
            return data
    
    @staticmethod
    def sanitize_input(data: Union[str, Dict]) -> Union[str, Dict]:
        """
        Sanitize input to prevent XSS and SQL injection.
        
        Args:
            data: Input data to sanitize
            
        Returns:
            Union[str, Dict]: Sanitized data
        """
        def clean_string(value: str) -> str:
            """Clean a single string value."""
            # Remove HTML tags
            value = re.sub(r'<[^>]*>', '', value)
            # Remove dangerous characters
            value = value.replace("'", "''")  # Escape single quotes
            value = value.replace('"', '&quot;')  # Escape double quotes
            value = value.replace('<', '&lt;')  # Escape less than
            value = value.replace('>', '&gt;')  # Escape greater than
            # Remove script tags
            value = re.sub(r'<script.*?</script>', '', value, flags=re.DOTALL)
            # Remove javascript protocol
            value = re.sub(r'javascript:', '', value, flags=re.IGNORECASE)
            return value.strip()
        
        if isinstance(data, dict):
            return {k: SecurityUtils.sanitize_input(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [SecurityUtils.sanitize_input(item) for item in data]
        elif isinstance(data, str):
            return clean_string(data)
        else:
            return data
    
    @staticmethod
    def validate_password_strength(password: str) -> Dict[str, Any]:
        """
        Validate password strength.
        
        Args:
            password: Password to validate
            
        Returns:
            Dict[str, Any]: Validation result
        """
        result = {
            'valid': True,
            'errors': [],
            'strength': 'weak'
        }
        
        # Check length
        if len(password) < 8:
            result['valid'] = False
            result['errors'].append('Password must be at least 8 characters long')
        
        # Check for uppercase
        if not re.search(r'[A-Z]', password):
            result['valid'] = False
            result['errors'].append('Password must contain at least one uppercase letter')
        
        # Check for lowercase
        if not re.search(r'[a-z]', password):
            result['valid'] = False
            result['errors'].append('Password must contain at least one lowercase letter')
        
        # Check for numbers
        if not re.search(r'\d', password):
            result['valid'] = False
            result['errors'].append('Password must contain at least one number')
        
        # Check for special characters
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            result['valid'] = False
            result['errors'].append('Password must contain at least one special character')
        
        # Calculate strength
        score = 0
        if len(password) >= 12:
            score += 1
        if re.search(r'[A-Z]', password) and re.search(r'[a-z]', password):
            score += 1
        if re.search(r'\d', password):
            score += 1
        if re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            score += 1
        if len(password) >= 16:
            score += 1
        
        if score >= 4:
            result['strength'] = 'strong'
        elif score >= 2:
            result['strength'] = 'medium'
        else:
            result['strength'] = 'weak'
        
        return result
    
    @staticmethod
    def hash_file(filepath: str, algorithm: str = 'sha256') -> str:
        """
        Calculate file hash.
        
        Args:
            filepath: Path to file
            algorithm: Hash algorithm
            
        Returns:
            str: File hash
        """
        hash_func = hashlib.new(algorithm)
        
        with open(filepath, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b''):
                hash_func.update(chunk)
        
        return hash_func.hexdigest()
    
    @staticmethod
    def generate_csrf_token() -> str:
        """
        Generate CSRF token.
        
        Returns:
            str: CSRF token
        """
        return secrets.token_hex(32)
    
    @staticmethod
    def verify_csrf_token(token: str, session_token: str) -> bool:
        """
        Verify CSRF token.
        
        Args:
            token: Token to verify
            session_token: Session token
            
        Returns:
            bool: True if valid
        """
        return secrets.compare_digest(token, session_token)
    
    @staticmethod
    def rate_limit_key(identifier: str) -> str:
        """
        Generate rate limit key.
        
        Args:
            identifier: Unique identifier
            
        Returns:
            str: Rate limit key
        """
        return f"rate_limit:{identifier}:{datetime.utcnow().strftime('%Y%m%d%H')}"
    
    @staticmethod
    def encrypt_sensitive_field(value: str, field_name: str) -> str:
        """
        Encrypt sensitive field using application key.
        
        Args:
            value: Value to encrypt
            field_name: Field name for key derivation
            
        Returns:
            str: Encrypted value
        """
        try:
            # Derive key from field name and secret
            key = SecurityUtils.generate_encryption_key(
                Config.SECRET_KEY + field_name,
                Config.SECRET_KEY.encode()[:16]
            )
            
            # Encrypt value
            return SecurityUtils.encrypt_data(value, key)
        except Exception as e:
            logger.error(f"Sensitive field encryption error: {str(e)}")
            raise
    
    @staticmethod
    def decrypt_sensitive_field(encrypted_value: str, field_name: str) -> str:
        """
        Decrypt sensitive field.
        
        Args:
            encrypted_value: Encrypted value
            field_name: Field name for key derivation
            
        Returns:
            str: Decrypted value
        """
        try:
            # Derive key from field name and secret
            key = SecurityUtils.generate_encryption_key(
                Config.SECRET_KEY + field_name,
                Config.SECRET_KEY.encode()[:16]
            )
            
            # Decrypt value
            return SecurityUtils.decrypt_data(encrypted_value, key)
        except Exception as e:
            logger.error(f"Sensitive field decryption error: {str(e)}")
            raise
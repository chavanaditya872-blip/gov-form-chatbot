"""
Test package for GovForm Assistant application.
Contains unit tests for all major components.
"""

import os
import sys
import pytest
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Test configuration
TEST_CONFIG = {
    'TESTING': True,
    'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
    'SQLALCHEMY_TRACK_MODIFICATIONS': False,
    'SECRET_KEY': 'test-secret-key',
    'JWT_SECRET_KEY': 'test-jwt-secret',
    'WTF_CSRF_ENABLED': False,
    'UPLOAD_FOLDER': 'test_uploads',
    'MAX_CONTENT_LENGTH': 16 * 1024 * 1024,
}

# Create test upload directory
test_upload_dir = Path('test_uploads')
test_upload_dir.mkdir(exist_ok=True)

__all__ = [
    'TEST_CONFIG',
    'test_upload_dir',
    'pytest',
]
"""
Authentication tests for GovForm Assistant.
Tests user registration, login, profile management, and security.
"""

import pytest
import json
from datetime import datetime
from models.user import User, Admin
from models import db
from utils.security import SecurityUtils

class TestUserRegistration:
    """Test user registration functionality."""
    
    def test_successful_registration(self, client, app):
        """Test successful user registration."""
        response = client.post('/api/auth/register', json={
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': 'NewUser@123',
            'full_name': 'New User',
            'phone_number': '9876543210'
        })
        
        assert response.status_code == 201
        data = response.get_json()
        assert 'access_token' in data
        assert data['user']['username'] == 'newuser'
    
    def test_duplicate_username(self, client, app, test_user):
        """Test registration with duplicate username."""
        response = client.post('/api/auth/register', json={
            'username': 'testuser',
            'email': 'another@example.com',
            'password': 'Test@123',
            'full_name': 'Another User'
        })
        
        assert response.status_code == 400
        assert 'error' in response.get_json()
    
    def test_duplicate_email(self, client, app, test_user):
        """Test registration with duplicate email."""
        response = client.post('/api/auth/register', json={
            'username': 'anotheruser',
            'email': 'test@example.com',
            'password': 'Test@123',
            'full_name': 'Another User'
        })
        
        assert response.status_code == 400
        assert 'error' in response.get_json()
    
    def test_missing_required_fields(self, client):
        """Test registration with missing fields."""
        response = client.post('/api/auth/register', json={
            'username': 'testuser'
        })
        
        assert response.status_code == 400
    
    def test_invalid_email(self, client):
        """Test registration with invalid email."""
        response = client.post('/api/auth/register', json={
            'username': 'testuser',
            'email': 'invalid-email',
            'password': 'Test@123',
            'full_name': 'Test User'
        })
        
        assert response.status_code == 400

class TestUserLogin:
    """Test user login functionality."""
    
    def test_successful_login(self, client, app, test_user):
        """Test successful login."""
        response = client.post('/api/auth/login', json={
            'username': 'testuser',
            'password': 'Test@123'
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'access_token' in data
        assert data['user']['username'] == 'testuser'
    
    def test_login_with_email(self, client, app, test_user):
        """Test login with email."""
        response = client.post('/api/auth/login', json={
            'username': 'test@example.com',
            'password': 'Test@123'
        })
        
        assert response.status_code == 200
        assert 'access_token' in response.get_json()
    
    def test_invalid_password(self, client, app, test_user):
        """Test login with wrong password."""
        response = client.post('/api/auth/login', json={
            'username': 'testuser',
            'password': 'WrongPassword'
        })
        
        assert response.status_code == 401
    
    def test_nonexistent_user(self, client):
        """Test login with non-existent user."""
        response = client.post('/api/auth/login', json={
            'username': 'nonexistent',
            'password': 'Test@123'
        })
        
        assert response.status_code == 401
    
    def test_missing_credentials(self, client):
        """Test login without credentials."""
        response = client.post('/api/auth/login', json={})
        
        assert response.status_code == 400

class TestUserProfile:
    """Test user profile functionality."""
    
    def test_get_profile(self, client, auth_headers):
        """Test getting user profile."""
        response = client.get('/api/auth/profile', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['username'] == 'testuser'
        assert data['email'] == 'test@example.com'
    
    def test_get_profile_without_auth(self, client):
        """Test getting profile without authentication."""
        response = client.get('/api/auth/profile')
        
        assert response.status_code == 401
    
    def test_update_profile(self, client, auth_headers):
        """Test updating user profile."""
        response = client.put('/api/auth/profile', 
            headers=auth_headers,
            json={
                'full_name': 'Updated Name',
                'phone_number': '9876543211',
                'city': 'Mumbai',
                'state': 'Maharashtra'
            }
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['user']['full_name'] == 'Updated Name'
    
    def test_update_profile_invalid_data(self, client, auth_headers):
        """Test updating profile with invalid data."""
        response = client.put('/api/auth/profile',
            headers=auth_headers,
            json={'email': 'invalid-email'}
        )
        
        assert response.status_code == 400

class TestPasswordManagement:
    """Test password management."""
    
    def test_password_hashing(self):
        """Test password hashing."""
        password = 'Test@123'
        hashed = SecurityUtils.hash_password(password)
        
        assert hashed != password
        assert SecurityUtils.verify_password(password, hashed)
        assert not SecurityUtils.verify_password('WrongPass', hashed)
    
    def test_password_strength(self):
        """Test password strength validation."""
        # Weak password
        result = SecurityUtils.validate_password_strength('weak')
        assert not result['valid']
        assert result['strength'] == 'weak'
        
        # Strong password
        result = SecurityUtils.validate_password_strength('Strong@123')
        assert result['valid']
        assert result['strength'] in ['medium', 'strong']
    
    def test_forgot_password(self, client, app, test_user):
        """Test forgot password."""
        response = client.post('/api/auth/forgot-password', json={
            'email': 'test@example.com'
        })
        
        assert response.status_code == 200
        assert 'message' in response.get_json()

class TestSecurity:
    """Test security features."""
    
    def test_token_generation(self):
        """Test JWT token generation."""
        token = SecurityUtils.generate_token(1)
        assert token is not None
        
        payload = SecurityUtils.verify_token(token)
        assert payload is not None
        assert payload['user_id'] == 1
    
    def test_expired_token(self):
        """Test expired token."""
        token = SecurityUtils.generate_token(1, expires_in=-1)
        payload = SecurityUtils.verify_token(token)
        assert payload is None
    
    def test_sanitize_input(self):
        """Test input sanitization."""
        malicious = '<script>alert("xss")</script>'
        sanitized = SecurityUtils.sanitize_input(malicious)
        assert '<script>' not in sanitized
    
    def test_mask_sensitive_data(self):
        """Test data masking."""
        data = {'password': 'secret123', 'email': 'test@example.com'}
        masked = SecurityUtils.mask_sensitive_data(data)
        
        assert masked['password'] != 'secret123'
        assert masked['email'] != 'test@example.com'
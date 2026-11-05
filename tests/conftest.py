"""
Pytest configuration and fixtures for GovForm Assistant tests.
"""

import pytest
import os
import sys
import tempfile
from pathlib import Path
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app import create_app
from models import db
from models.user import User, Admin
from models.form import GovernmentForm, FormField, RequiredDocument
from models.application import Application, ApplicationAnswer

@pytest.fixture
def app():
    """Create and configure test app."""
    app = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'SQLALCHEMY_TRACK_MODIFICATIONS': False,
        'SECRET_KEY': 'test-secret-key',
        'JWT_SECRET_KEY': 'test-jwt-secret',
        'WTF_CSRF_ENABLED': False,
        'UPLOAD_FOLDER': tempfile.mkdtemp(),
        'MAX_CONTENT_LENGTH': 16 * 1024 * 1024,
    })
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()

@pytest.fixture
def runner(app):
    """Create test CLI runner."""
    return app.test_cli_runner()

@pytest.fixture
def auth_headers(app):
    """Create auth headers for test user."""
    with app.app_context():
        user = User(
            username='testuser',
            email='test@example.com',
            full_name='Test User',
            phone_number='9876543210'
        )
        user.set_password('Test@123')
        db.session.add(user)
        db.session.commit()
        
        from flask_jwt_extended import create_access_token
        token = create_access_token(identity=user.id)
        
        return {'Authorization': f'Bearer {token}'}

@pytest.fixture
def admin_headers(app):
    """Create auth headers for admin user."""
    with app.app_context():
        admin = Admin(
            username='testadmin',
            email='admin@example.com',
            full_name='Test Admin',
            role='super_admin'
        )
        admin.set_password('Admin@123')
        db.session.add(admin)
        db.session.commit()
        
        from flask_jwt_extended import create_access_token
        token = create_access_token(identity=admin.id)
        
        return {'Authorization': f'Bearer {token}'}

@pytest.fixture
def test_user(app):
    """Create test user."""
    with app.app_context():
        user = User(
            username='testuser',
            email='test@example.com',
            full_name='Test User',
            phone_number='9876543210'
        )
        user.set_password('Test@123')
        db.session.add(user)
        db.session.commit()
        return user

@pytest.fixture
def test_admin(app):
    """Create test admin."""
    with app.app_context():
        admin = Admin(
            username='testadmin',
            email='admin@example.com',
            full_name='Test Admin',
            role='super_admin'
        )
        admin.set_password('Admin@123')
        db.session.add(admin)
        db.session.commit()
        return admin

@pytest.fixture
def test_form(app, test_admin):
    """Create test form."""
    with app.app_context():
        form = GovernmentForm(
            form_code='TEST-001',
            form_name='Test Form',
            department='Test Department',
            category='Test',
            description='Test form description',
            fee_amount=100.00,
            requires_payment=False,
            created_by=test_admin.id
        )
        db.session.add(form)
        db.session.commit()
        return form

@pytest.fixture
def test_fields(app, test_form):
    """Create test form fields."""
    with app.app_context():
        fields = [
            FormField(
                form_id=test_form.id,
                field_name='full_name',
                field_label='Full Name',
                field_type='text',
                is_required=True,
                field_order=1,
                placeholder='Enter name',
                help_text='Enter your full name',
                example_value='John Doe'
            ),
            FormField(
                form_id=test_form.id,
                field_name='email',
                field_label='Email Address',
                field_type='email',
                is_required=True,
                field_order=2,
                placeholder='Enter email',
                help_text='Enter valid email'
            ),
            FormField(
                form_id=test_form.id,
                field_name='phone',
                field_label='Phone Number',
                field_type='phone',
                is_required=True,
                field_order=3,
                placeholder='Enter phone'
            ),
            FormField(
                form_id=test_form.id,
                field_name='age',
                field_label='Age',
                field_type='number',
                is_required=False,
                field_order=4,
                validation_rules={'min_value': 18, 'max_value': 100}
            )
        ]
        
        for field in fields:
            db.session.add(field)
        db.session.commit()
        
        return fields

@pytest.fixture
def test_application(app, test_user, test_form):
    """Create test application."""
    with app.app_context():
        application = Application(
            user_id=test_user.id,
            form_id=test_form.id,
            status='draft'
        )
        application.generate_application_number()
        db.session.add(application)
        db.session.commit()
        return application
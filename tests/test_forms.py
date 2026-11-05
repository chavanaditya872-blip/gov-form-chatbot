"""
Form management tests for GovForm Assistant.
Tests form CRUD operations, field management, and document requirements.
"""

import pytest
import json
from models.form import GovernmentForm, FormField, RequiredDocument
from models import db

class TestFormOperations:
    """Test form CRUD operations."""
    
    def test_get_all_forms(self, client, auth_headers, test_form):
        """Test getting all forms."""
        response = client.get('/api/forms', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'forms' in data
        assert len(data['forms']) > 0
    
    def test_get_form_by_id(self, client, auth_headers, test_form):
        """Test getting form by ID."""
        response = client.get(f'/api/forms/{test_form.id}', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['form_name'] == 'Test Form'
        assert data['form_code'] == 'TEST-001'
    
    def test_get_nonexistent_form(self, client, auth_headers):
        """Test getting non-existent form."""
        response = client.get('/api/forms/99999', headers=auth_headers)
        
        assert response.status_code == 404
    
    def test_get_form_with_fields(self, client, auth_headers, test_form, test_fields):
        """Test getting form with fields."""
        response = client.get(f'/api/forms/{test_form.id}', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'fields' in data
        assert len(data['fields']) == 4

class TestFormAdminOperations:
    """Test admin form operations."""
    
    def test_admin_create_form(self, client, admin_headers):
        """Test admin creating form."""
        response = client.post('/api/admin/forms',
            headers=admin_headers,
            json={
                'form_code': 'ADMIN-001',
                'form_name': 'Admin Test Form',
                'department': 'Test Dept',
                'category': 'Test',
                'description': 'Test description'
            }
        )
        
        assert response.status_code == 201
        data = response.get_json()
        assert data['form_code'] == 'ADMIN-001'
    
    def test_admin_update_form(self, client, admin_headers, test_form):
        """Test admin updating form."""
        response = client.put(f'/api/admin/forms/{test_form.id}',
            headers=admin_headers,
            json={
                'form_name': 'Updated Form Name',
                'description': 'Updated description'
            }
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['form_name'] == 'Updated Form Name'
    
    def test_admin_delete_form(self, client, admin_headers, test_form):
        """Test admin deleting form."""
        response = client.delete(f'/api/admin/forms/{test_form.id}',
            headers=admin_headers
        )
        
        assert response.status_code == 200
    
    def test_non_admin_cannot_create_form(self, client, auth_headers):
        """Test non-admin cannot create form."""
        response = client.post('/api/admin/forms',
            headers=auth_headers,
            json={
                'form_code': 'TEST-002',
                'form_name': 'Test Form 2',
                'department': 'Test',
                'category': 'Test'
            }
        )
        
        assert response.status_code == 403

class TestFormFields:
    """Test form field operations."""
    
    def test_get_form_fields(self, client, auth_headers, test_form, test_fields):
        """Test getting form fields."""
        response = client.get(f'/api/forms/{test_form.id}/fields', 
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'fields' in data
        assert len(data['fields']) == 4
    
    def test_field_order(self, client, auth_headers, test_form, test_fields):
        """Test field ordering."""
        response = client.get(f'/api/forms/{test_form.id}/fields',
            headers=auth_headers
        )
        
        data = response.get_json()
        fields = data['fields']
        
        # Check fields are ordered
        for i in range(len(fields) - 1):
            assert fields[i]['field_order'] < fields[i + 1]['field_order']
    
    def test_add_field(self, client, admin_headers, test_form):
        """Test adding field to form."""
        response = client.post('/api/admin/fields',
            headers=admin_headers,
            json={
                'form_id': test_form.id,
                'field_name': 'address',
                'field_label': 'Address',
                'field_type': 'textarea',
                'field_order': 5,
                'is_required': True
            }
        )
        
        assert response.status_code == 201
    
    def test_required_field_validation(self, client, auth_headers, test_form, test_fields):
        """Test required field validation."""
        response = client.get(f'/api/forms/{test_form.id}/fields',
            headers=auth_headers
        )
        
        data = response.get_json()
        required_fields = [f for f in data['fields'] if f['is_required']]
        
        assert len(required_fields) == 3  # 3 required fields out of 4

class TestFormCategories:
    """Test form categories."""
    
    def test_get_categories(self, client, auth_headers, test_form):
        """Test getting form categories."""
        response = client.get('/api/forms/categories', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'categories' in data
        assert 'Test' in data['categories']
    
    def test_filter_by_category(self, client, auth_headers, test_form):
        """Test filtering forms by category."""
        response = client.get('/api/forms?category=Test', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert all(f['category'] == 'Test' for f in data['forms'])

class TestRequiredDocuments:
    """Test required documents."""
    
    def test_add_required_document(self, client, admin_headers, test_form):
        """Test adding required document."""
        response = client.post(f'/api/admin/forms/{test_form.id}/documents',
            headers=admin_headers,
            json={
                'document_name': 'Identity Proof',
                'document_type': 'id_proof',
                'is_required': True,
                'description': 'Aadhaar card or passport'
            }
        )
        
        assert response.status_code == 201
    
    def test_get_required_documents(self, client, auth_headers, test_form):
        """Test getting required documents."""
        response = client.get(f'/api/forms/{test_form.id}/documents',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'documents' in data
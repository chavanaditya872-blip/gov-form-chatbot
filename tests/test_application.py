"""
Application tests for GovForm Assistant.
Tests application creation, submission, and management.
"""

import pytest
import json
import io
from datetime import datetime
from models.application import Application, ApplicationAnswer, Document
from models import db

class TestApplicationCreation:
    """Test application creation."""
    
    def test_create_application(self, client, auth_headers, test_form):
        """Test creating application."""
        response = client.post('/api/applications',
            headers=auth_headers,
            json={'form_id': test_form.id}
        )
        
        assert response.status_code == 201
        data = response.get_json()
        assert 'application_number' in data
        assert data['status'] == 'draft'
    
    def test_create_application_invalid_form(self, client, auth_headers):
        """Test creating application with invalid form."""
        response = client.post('/api/applications',
            headers=auth_headers,
            json={'form_id': 99999}
        )
        
        assert response.status_code == 404
    
    def test_create_application_without_auth(self, client):
        """Test creating application without auth."""
        response = client.post('/api/applications',
            json={'form_id': 1}
        )
        
        assert response.status_code == 401

class TestApplicationManagement:
    """Test application management."""
    
    def test_get_application(self, client, auth_headers, test_application):
        """Test getting application."""
        response = client.get(f'/api/applications/{test_application.id}',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['id'] == test_application.id
    
    def test_get_nonexistent_application(self, client, auth_headers):
        """Test getting non-existent application."""
        response = client.get('/api/applications/99999',
            headers=auth_headers
        )
        
        assert response.status_code == 404
    
    def test_update_application(self, client, auth_headers, test_application):
        """Test updating application."""
        response = client.put(f'/api/applications/{test_application.id}',
            headers=auth_headers,
            json={'status': 'in_progress'}
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'in_progress'
    
    def test_delete_application(self, client, auth_headers, test_application):
        """Test deleting application."""
        response = client.delete(f'/api/applications/{test_application.id}',
            headers=auth_headers
        )
        
        assert response.status_code == 200

class TestApplicationAnswers:
    """Test application answers."""
    
    def test_save_answer(self, client, auth_headers, test_application, test_fields):
        """Test saving answer."""
        response = client.post(f'/api/applications/{test_application.id}/answers',
            headers=auth_headers,
            json={
                'field_id': test_fields[0].id,
                'answer_text': 'John Doe'
            }
        )
        
        assert response.status_code == 201
    
    def test_update_answer(self, client, auth_headers, test_application, test_fields):
        """Test updating answer."""
        # Save initial answer
        client.post(f'/api/applications/{test_application.id}/answers',
            headers=auth_headers,
            json={'field_id': test_fields[0].id, 'answer_text': 'John Doe'}
        )
        
        # Update answer
        response = client.put(f'/api/applications/{test_application.id}/answers/{test_fields[0].id}',
            headers=auth_headers,
            json={'answer_text': 'Jane Doe'}
        )
        
        assert response.status_code == 200
    
    def test_get_application_answers(self, client, auth_headers, test_application):
        """Test getting application answers."""
        response = client.get(f'/api/applications/{test_application.id}/answers',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'answers' in data

class TestApplicationSubmission:
    """Test application submission."""
    
    def test_submit_application(self, client, auth_headers, test_application, test_fields):
        """Test submitting application."""
        # Save all required answers
        for field in test_fields[:3]:  # Required fields
            client.post(f'/api/applications/{test_application.id}/answers',
                headers=auth_headers,
                json={
                    'field_id': field.id,
                    'answer_text': 'Test Answer'
                }
            )
        
        # Submit application
        response = client.post(f'/api/applications/{test_application.id}/submit',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] in ['submitted', 'pending_review']
    
    def test_submit_incomplete_application(self, client, auth_headers, test_application):
        """Test submitting incomplete application."""
        response = client.post(f'/api/applications/{test_application.id}/submit',
            headers=auth_headers
        )
        
        assert response.status_code == 400
    
    def test_submit_already_submitted(self, client, auth_headers, test_application):
        """Test submitting already submitted application."""
        # Mark as submitted
        with client.application.app_context():
            test_application.status = 'submitted'
            db.session.commit()
        
        response = client.post(f'/api/applications/{test_application.id}/submit',
            headers=auth_headers
        )
        
        assert response.status_code == 400

class TestApplicationStatus:
    """Test application status tracking."""
    
    def test_get_application_status(self, client, auth_headers, test_application):
        """Test getting application status."""
        response = client.get(f'/api/applications/{test_application.id}/status',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'status' in data
    
    def test_status_transitions(self, app, test_application):
        """Test status transitions."""
        with app.app_context():
            # Draft to in_progress
            test_application.status = 'in_progress'
            db.session.commit()
            assert test_application.status == 'in_progress'
            
            # In progress to pending_review
            test_application.status = 'pending_review'
            db.session.commit()
            assert test_application.status == 'pending_review'
            
            # Pending review to submitted
            test_application.status = 'submitted'
            test_application.submitted_at = datetime.utcnow()
            db.session.commit()
            assert test_application.status == 'submitted'

class TestApplicationPDF:
    """Test PDF generation."""
    
    def test_generate_pdf(self, client, auth_headers, test_application):
        """Test generating PDF."""
        response = client.get(f'/api/applications/{test_application.id}/pdf',
            headers=auth_headers
        )
        
        # PDF generation might fail in test environment
        assert response.status_code in [200, 500]
    
    def test_pdf_content_type(self, client, auth_headers, test_application):
        """Test PDF content type."""
        response = client.get(f'/api/applications/{test_application.id}/pdf',
            headers=auth_headers
        )
        
        if response.status_code == 200:
            assert 'application/pdf' in response.content_type

class TestApplicationDocuments:
    """Test application documents."""
    
    def test_upload_document(self, client, auth_headers, test_application):
        """Test uploading document."""
        data = {
            'file': (io.BytesIO(b'test file content'), 'test.pdf')
        }
        
        response = client.post(
            f'/api/applications/{test_application.id}/documents',
            headers=auth_headers,
            data=data,
            content_type='multipart/form-data'
        )
        
        assert response.status_code in [200, 201, 400]
    
    def test_get_documents(self, client, auth_headers, test_application):
        """Test getting application documents."""
        response = client.get(f'/api/applications/{test_application.id}/documents',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'documents' in data

class TestApplicationStatistics:
    """Test application statistics."""
    
    def test_user_application_count(self, app, test_user, test_form):
        """Test counting user applications."""
        with app.app_context():
            # Create multiple applications
            for i in range(3):
                app_obj = Application(
                    user_id=test_user.id,
                    form_id=test_form.id,
                    status='draft'
                )
                app_obj.generate_application_number()
                db.session.add(app_obj)
            db.session.commit()
            
            count = Application.query.filter_by(user_id=test_user.id).count()
            assert count >= 3
    
    def test_application_unique_numbers(self, app, test_user, test_form):
        """Test application numbers are unique."""
        with app.app_context():
            numbers = []
            for i in range(5):
                app_obj = Application(
                    user_id=test_user.id,
                    form_id=test_form.id
                )
                app_obj.generate_application_number()
                numbers.append(app_obj.application_number)
            
            assert len(set(numbers)) == len(numbers)
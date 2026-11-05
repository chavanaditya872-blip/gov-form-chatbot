"""
Integration tests for GovForm Assistant.
Tests end-to-end flows and interactions between components.
"""

import pytest
import json
from models import db
from models.user import User
from models.form import GovernmentForm, FormField
from models.application import Application, ApplicationAnswer

class TestCompleteFlow:
    """Test complete application flow."""
    
    def test_full_application_flow(self, client, app):
        """Test complete flow: register → login → apply → submit."""
        
        # 1. Register user
        register_response = client.post('/api/auth/register', json={
            'username': 'flowuser',
            'email': 'flow@example.com',
            'password': 'Flow@123',
            'full_name': 'Flow User'
        })
        assert register_response.status_code == 201
        token = register_response.get_json()['access_token']
        headers = {'Authorization': f'Bearer {token}'}
        
        # 2. Create form (as admin)
        with app.app_context():
            admin = User(username='flowadmin', email='flowadmin@example.com',
                        full_name='Flow Admin')
            admin.set_password('Admin@123')
            db.session.add(admin)
            db.session.commit()
            
            form = GovernmentForm(
                form_code='FLOW-001',
                form_name='Flow Test Form',
                department='Test',
                category='Test',
                created_by=admin.id
            )
            db.session.add(form)
            db.session.commit()
            
            fields = [
                FormField(form_id=form.id, field_name='name',
                         field_label='Name', field_type='text',
                         is_required=True, field_order=1),
                FormField(form_id=form.id, field_name='email',
                         field_label='Email', field_type='email',
                         is_required=True, field_order=2),
            ]
            for field in fields:
                db.session.add(field)
            db.session.commit()
            
            form_id = form.id
            field_ids = [f.id for f in fields]
        
        # 3. Start chat session
        chat_response = client.post('/api/chatbot/start',
            headers=headers,
            json={'form_id': form_id}
        )
        assert chat_response.status_code == 200
        chat_data = chat_response.get_json()
        session_id = chat_data['session_id']
        application_id = chat_data['application_id']
        
        # 4. Answer questions
        answer_response = client.post('/api/chatbot/message',
            headers=headers,
            json={
                'session_id': session_id,
                'message': 'John Flow',
                'field_id': field_ids[0]
            }
        )
        assert answer_response.status_code == 200
        
        answer_response = client.post('/api/chatbot/message',
            headers=headers,
            json={
                'session_id': session_id,
                'message': 'john.flow@example.com',
                'field_id': field_ids[1]
            }
        )
        assert answer_response.status_code == 200
        
        # 5. Get application
        app_response = client.get(f'/api/applications/{application_id}',
            headers=headers
        )
        assert app_response.status_code == 200
        app_data = app_response.get_json()
        assert app_data['status'] in ['in_progress', 'pending_review']
    
    def test_chatbot_validation_flow(self, client, auth_headers, test_form, test_fields):
        """Test chatbot validation flow."""
        
        # Start chat
        start_response = client.post('/api/chatbot/start',
            headers=auth_headers,
            json={'form_id': test_form.id}
        )
        session_id = start_response.get_json()['session_id']
        
        # Send invalid answer
        invalid_response = client.post('/api/chatbot/message',
            headers=auth_headers,
            json={
                'session_id': session_id,
                'message': 'invalid-email',
                'field_id': test_fields[1].id  # Email field
            }
        )
        
        assert invalid_response.status_code == 200
        # Should still be on same field
        assert 'invalid' in invalid_response.get_json()['message'].lower()
        
        # Send valid answer
        valid_response = client.post('/api/chatbot/message',
            headers=auth_headers,
            json={
                'session_id': session_id,
                'message': 'valid@example.com',
                'field_id': test_fields[1].id
            }
        )
        
        assert valid_response.status_code == 200
    
    def test_application_lifecycle(self, client, app, auth_headers, test_form):
        """Test application lifecycle from draft to submitted."""
        
        # Create application
        create_response = client.post('/api/applications',
            headers=auth_headers,
            json={'form_id': test_form.id}
        )
        assert create_response.status_code == 201
        application_id = create_response.get_json()['id']
        
        # Update status to in_progress
        update_response = client.put(f'/api/applications/{application_id}',
            headers=auth_headers,
            json={'status': 'in_progress'}
        )
        assert update_response.status_code == 200
        
        # Update status to pending_review
        update_response = client.put(f'/api/applications/{application_id}',
            headers=auth_headers,
            json={'status': 'pending_review'}
        )
        assert update_response.status_code == 200
        
        # Get final status
        get_response = client.get(f'/api/applications/{application_id}',
            headers=auth_headers
        )
        assert get_response.get_json()['status'] == 'pending_review'

class TestErrorHandling:
    """Test error handling."""
    
    def test_404_handler(self, client):
        """Test 404 error handler."""
        response = client.get('/api/nonexistent')
        assert response.status_code == 404
    
    def test_invalid_json(self, client):
        """Test invalid JSON handling."""
        response = client.post('/api/auth/register',
            data='invalid json',
            content_type='application/json'
        )
        assert response.status_code in [400, 500]
    
    def test_method_not_allowed(self, client):
        """Test method not allowed."""
        response = client.put('/api/health')
        assert response.status_code == 405

class TestPerformance:
    """Test performance metrics."""
    
    def test_response_time(self, client):
        """Test API response time."""
        import time
        
        start = time.time()
        response = client.get('/api/health')
        end = time.time()
        
        assert response.status_code == 200
        assert (end - start) < 1.0  # Should respond within 1 second
    
    def test_concurrent_requests(self, client):
        """Test concurrent requests."""
        import concurrent.futures
        
        def make_request():
            return client.get('/api/health')
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(make_request) for _ in range(10)]
            results = [f.result() for f in futures]
        
        assert all(r.status_code == 200 for r in results)
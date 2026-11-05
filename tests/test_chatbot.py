"""
Chatbot tests for GovForm Assistant.
Tests conversational flow, question generation, and AI responses.
"""

import pytest
import json
from models.chat import ChatSession, ChatMessage
from models.application import Application
from services.ai_service import AIService
from services.validation_service import ValidationService
from models import db

class TestChatSession:
    """Test chat session management."""
    
    def test_start_chat_session(self, client, auth_headers, test_form):
        """Test starting chat session."""
        response = client.post('/api/chatbot/start',
            headers=auth_headers,
            json={
                'form_id': test_form.id,
                'language': 'en'
            }
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'session_id' in data
        assert 'application_id' in data
        assert 'message' in data
        assert 'next_question' in data
    
    def test_start_chat_invalid_form(self, client, auth_headers):
        """Test starting chat with invalid form."""
        response = client.post('/api/chatbot/start',
            headers=auth_headers,
            json={'form_id': 99999}
        )
        
        assert response.status_code == 404
    
    def test_start_chat_without_auth(self, client):
        """Test starting chat without authentication."""
        response = client.post('/api/chatbot/start',
            json={'form_id': 1}
        )
        
        assert response.status_code == 401

class TestChatMessages:
    """Test chat message handling."""
    
    def test_send_message(self, client, auth_headers, test_form, test_fields):
        """Test sending message to chatbot."""
        # Start chat
        start_response = client.post('/api/chatbot/start',
            headers=auth_headers,
            json={'form_id': test_form.id}
        )
        session_data = start_response.get_json()
        session_id = session_data['session_id']
        
        # Send answer
        response = client.post('/api/chatbot/message',
            headers=auth_headers,
            json={
                'session_id': session_id,
                'message': 'John Doe',
                'field_id': test_fields[0].id
            }
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'message' in data
        assert 'next_question' in data
    
    def test_invalid_field_answer(self, client, auth_headers, test_form, test_fields):
        """Test sending invalid answer."""
        # Start chat
        start_response = client.post('/api/chatbot/start',
            headers=auth_headers,
            json={'form_id': test_form.id}
        )
        session_id = start_response.get_json()['session_id']
        
        # Send invalid email
        response = client.post('/api/chatbot/message',
            headers=auth_headers,
            json={
                'session_id': session_id,
                'message': 'invalid-email',
                'field_id': test_fields[1].id  # Email field
            }
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'error' in data['message'].lower() or 'invalid' in data['message'].lower()
    
    def test_get_chat_history(self, client, auth_headers, test_form):
        """Test getting chat history."""
        # Start chat
        start_response = client.post('/api/chatbot/start',
            headers=auth_headers,
            json={'form_id': test_form.id}
        )
        session_id = start_response.get_json()['session_id']
        
        # Get history
        response = client.get(f'/api/chatbot/history/{session_id}',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'messages' in data
        assert len(data['messages']) > 0

class TestAIQuestionGeneration:
    """Test AI question generation."""
    
    def test_next_question(self, test_form, test_fields):
        """Test getting next question."""
        ai_service = AIService()
        
        question = ai_service.get_next_question(test_form.id, 0)
        
        assert question is not None
        assert question['field_name'] == 'full_name'
        assert question['field_type'] == 'text'
    
    def test_question_ordering(self, test_form, test_fields):
        """Test question ordering."""
        ai_service = AIService()
        
        question1 = ai_service.get_next_question(test_form.id, 0)
        question2 = ai_service.get_next_question(test_form.id, 1)
        
        assert question1['field_order'] < question2['field_order']
    
    def test_complete_all_questions(self, test_form, test_fields):
        """Test completing all questions."""
        ai_service = AIService()
        
        # Get last question
        result = ai_service.get_next_question(test_form.id, len(test_fields))
        
        assert result is not None
        assert result.get('complete', False)

class TestAIValidation:
    """Test AI validation."""
    
    def test_validate_text_field(self, test_fields):
        """Test validating text field."""
        validation_service = ValidationService()
        
        result = validation_service.validate_field(test_fields[0].id, 'John Doe')
        assert result['valid']
    
    def test_validate_email_field(self, test_fields):
        """Test validating email field."""
        validation_service = ValidationService()
        
        # Valid email
        result = validation_service.validate_field(test_fields[1].id, 'john@example.com')
        assert result['valid']
        
        # Invalid email
        result = validation_service.validate_field(test_fields[1].id, 'invalid-email')
        assert not result['valid']
    
    def test_validate_phone_field(self, test_fields):
        """Test validating phone field."""
        validation_service = ValidationService()
        
        # Valid phone
        result = validation_service.validate_field(test_fields[2].id, '9876543210')
        assert result['valid']
        
        # Invalid phone
        result = validation_service.validate_field(test_fields[2].id, '12345')
        assert not result['valid']
    
    def test_validate_number_field(self, test_fields):
        """Test validating number field."""
        validation_service = ValidationService()
        
        # Valid number
        result = validation_service.validate_field(test_fields[3].id, '25')
        assert result['valid']
        
        # Below minimum
        result = validation_service.validate_field(test_fields[3].id, '15')
        assert not result['valid']

class TestAIResponse:
    """Test AI response generation."""
    
    def test_generate_response(self):
        """Test generating AI response."""
        ai_service = AIService()
        
        result = ai_service.generate_response(
            'Hello',
            {'chat_history': []},
            'en'
        )
        
        assert result is not None
        assert 'response' in result or 'error' in result
    
    def test_detect_intent(self):
        """Test intent detection."""
        ai_service = AIService()
        
        # Greeting intent
        assert ai_service._detect_intent('Hello') == 'greeting'
        
        # Help intent
        assert ai_service._detect_intent('Can you help me?') == 'help'
        
        # Skip intent
        assert ai_service._detect_intent('Skip this question') == 'skip'
        
        # Back intent
        assert ai_service._detect_intent('Go back') == 'back'
        
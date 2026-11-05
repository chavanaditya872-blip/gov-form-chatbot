from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from services.ai_service import AIService
from services.validation_service import ValidationService
from models.form import GovernmentForm, FormField
from models.application import Application, ApplicationAnswer
from models.chat import ChatSession, ChatMessage
import logging
import uuid
from datetime import datetime

logger = logging.getLogger(__name__)
chatbot_bp = Blueprint('chatbot', __name__)
ai_service = AIService()
validation_service = ValidationService()

@chatbot_bp.route('/start', methods=['POST'])
@jwt_required()
def start_chat():
    """Start a new chat session"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        form_id = data.get('form_id')
        language = data.get('language', 'en')
        
        # Validate form
        form = GovernmentForm.query.get(form_id)
        if not form:
            return jsonify({'error': 'Form not found'}), 404
        
        # Create application
        from app import db
        application = Application(
            user_id=user_id,
            form_id=form_id,
            status='in_progress'
        )
        application.generate_application_number()
        db.session.add(application)
        db.session.commit()
        
        # Create chat session
        session_token = str(uuid.uuid4())
        chat_session = ChatSession(
            user_id=user_id,
            application_id=application.id,
            form_id=form_id,
            session_token=session_token,
            language=language
        )
        db.session.add(chat_session)
        db.session.commit()
        
        # Get form fields
        form_data = ai_service.extract_form_fields(form_id)
        
        # Create welcome message
        welcome_message = f"Hello! I'm your AI assistant for the {form.form_name} application. "
        welcome_message += "I'll guide you through the application process step by step. "
        welcome_message += "Let's start with your personal information."
        
        # Save bot message
        bot_message = ChatMessage(
            session_id=chat_session.id,
            sender='bot',
            message_text=welcome_message,
            message_type='info'
        )
        db.session.add(bot_message)
        db.session.commit()
        
        # Get first question
        first_question = ai_service.get_next_question(form_id, 0)
        
        response_data = {
            'session_id': chat_session.id,
            'session_token': session_token,
            'application_id': application.id,
            'form': form.to_dict(),
            'total_fields': form_data['total_fields'],
            'current_step': 0,
            'message': welcome_message,
            'next_question': first_question
        }
        
        return jsonify(response_data), 200
        
    except Exception as e:
        logger.error(f"Start chat error: {str(e)}")
        return jsonify({'error': 'Failed to start chat'}), 500

@chatbot_bp.route('/message', methods=['POST'])
@jwt_required()
def send_message():
    """Send message to chatbot"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        session_id = data.get('session_id')
        message_text = data.get('message')
        current_field_id = data.get('field_id')
        
        # Get chat session
        chat_session = ChatSession.query.get(session_id)
        if not chat_session or chat_session.user_id != user_id:
            return jsonify({'error': 'Invalid session'}), 404
        
        # Get application
        application = Application.query.get(chat_session.application_id)
        if not application:
            return jsonify({'error': 'Application not found'}), 404
        
        # Save user message
        from app import db
        user_message = ChatMessage(
            session_id=session_id,
            sender='user',
            message_text=message_text,
            message_type='answer',
            field_id=current_field_id
        )
        db.session.add(user_message)
        db.session.commit()
        
        # Detect intent
        intent = ai_service._detect_intent(message_text)
        
        if intent == 'back':
            # Go back to previous field
            if application.current_step > 1:
                application.current_step -= 1
                db.session.commit()
                
                previous_field = FormField.query.filter_by(
                    form_id=application.form_id,
                    field_order=application.current_step - 1
                ).first()
                
                if previous_field:
                    response_message = f"Let's go back to {previous_field.field_label}."
                    next_question = ai_service._format_question(previous_field)
                else:
                    response_message = "Let's go back to the previous question."
                    next_question = ai_service.get_next_question(
                        application.form_id, 
                        application.current_step - 1
                    )
            else:
                response_message = "You're already at the first question."
                next_question = ai_service.get_next_question(
                    application.form_id, 
                    application.current_step - 1
                )
        
        elif intent == 'skip' and current_field_id:
            # Skip optional field
            field = FormField.query.get(current_field_id)
            
            if field and not field.is_required:
                # Save empty answer
                answer = ApplicationAnswer(
                    application_id=application.id,
                    field_id=field.id,
                    answer_text='',
                    is_verified=True
                )
                db.session.add(answer)
                db.session.commit()
                
                application.current_step += 1
                db.session.commit()
                
                next_question = ai_service.get_next_question(
                    application.form_id,
                    application.current_step - 1
                )
                response_message = f"Skipped {field.field_label}. "
                response_message += next_question.get('question', '')
            else:
                response_message = "This field is required and cannot be skipped."
                next_question = ai_service.get_next_question(
                    application.form_id,
                    application.current_step - 1
                )
        
        elif current_field_id:
            # Validate answer
            validation_result = validation_service.validate_field(current_field_id, message_text)
            
            if validation_result['valid']:
                # Save answer
                existing_answer = ApplicationAnswer.query.filter_by(
                    application_id=application.id,
                    field_id=current_field_id
                ).first()
                
                if existing_answer:
                    existing_answer.answer_text = message_text
                    existing_answer.is_verified = True
                    existing_answer.updated_at = datetime.utcnow()
                else:
                    answer = ApplicationAnswer(
                        application_id=application.id,
                        field_id=current_field_id,
                        answer_text=message_text,
                        is_verified=True
                    )
                    db.session.add(answer)
                
                db.session.commit()
                
                # Move to next question
                application.current_step += 1
                db.session.commit()
                
                next_question = ai_service.get_next_question(
                    application.form_id,
                    application.current_step - 1
                )
                
                if next_question.get('complete'):
                    response_message = "Great! You have completed all the questions. "
                    response_message += "Let me show you a summary of your application."
                    application.status = 'pending_review'
                    db.session.commit()
                else:
                    response_message = f"Thank you! {next_question.get('question', '')}"
            else:
                response_message = validation_result['error']
                next_question = ai_service._format_question(FormField.query.get(current_field_id))
        
        else:
            # Handle general queries
            ai_response = ai_service.generate_response(
                message_text,
                {'chat_history': []},
                chat_session.language
            )
            response_message = ai_response['response']
            next_question = ai_service.get_next_question(
                application.form_id,
                application.current_step - 1
            )
        
        # Save bot response
        bot_message = ChatMessage(
            session_id=session_id,
            sender='bot',
            message_text=response_message,
            message_type='text'
        )
        db.session.add(bot_message)
        db.session.commit()
        
        return jsonify({
            'message': response_message,
            'next_question': next_question,
            'current_step': application.current_step,
            'is_complete': application.status == 'pending_review'
        }), 200
        
    except Exception as e:
        logger.error(f"Send message error: {str(e)}")
        return jsonify({'error': 'Failed to process message'}), 500

@chatbot_bp.route('/history/<int:session_id>', methods=['GET'])
@jwt_required()
def get_chat_history(session_id):
    """Get chat history"""
    try:
        user_id = get_jwt_identity()
        
        chat_session = ChatSession.query.get(session_id)
        if not chat_session or chat_session.user_id != user_id:
            return jsonify({'error': 'Invalid session'}), 404
        
        messages = ChatMessage.query.filter_by(session_id=session_id).order_by(
            ChatMessage.created_at
        ).all()
        
        return jsonify({
            'messages': [{
                'id': msg.id,
                'sender': msg.sender,
                'message_text': msg.message_text,
                'message_type': msg.message_type,
                'created_at': msg.created_at.isoformat()
            } for msg in messages]
        }), 200
        
    except Exception as e:
        logger.error(f"Get chat history error: {str(e)}")
        return jsonify({'error': 'Failed to get chat history'}), 500
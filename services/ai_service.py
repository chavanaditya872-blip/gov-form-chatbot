import openai
import json
import logging
from datetime import datetime
from config import Config
from models.form import GovernmentForm, FormField
from models.application import Application, ApplicationAnswer
from services.validation_service import ValidationService

logger = logging.getLogger(__name__)

class AIService:
    def __init__(self):
        self.api_key = Config.AI_API_KEY
        self.model = Config.AI_MODEL
        openai.api_key = self.api_key
        self.validation_service = ValidationService()
    
    def generate_response(self, user_message, context, language='en'):
        """Generate AI response based on user message and context"""
        try:
            # Prepare the conversation context
            messages = self._prepare_messages(user_message, context, language)
            
            # Call OpenAI API
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=500
            )
            
            # Extract response text
            bot_response = response.choices[0].message.content
            
            return {
                'success': True,
                'response': bot_response,
                'intent': self._detect_intent(user_message),
                'language': language
            }
        except Exception as e:
            logger.error(f"Error generating AI response: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'response': "I'm sorry, I'm having trouble understanding. Could you please rephrase your question?"
            }
    
    def _prepare_messages(self, user_message, context, language):
        """Prepare messages for OpenAI API"""
        system_prompt = self._get_system_prompt(language)
        
        messages = [
            {"role": "system", "content": system_prompt}
        ]
        
        # Add context messages
        if 'chat_history' in context:
            for msg in context['chat_history'][-10:]:  # Last 10 messages
                messages.append({
                    "role": msg.get('role', 'user'),
                    "content": msg.get('content', '')
                })
        
        # Add current user message
        messages.append({"role": "user", "content": user_message})
        
        return messages
    
    def _get_system_prompt(self, language='en'):
        """Get system prompt based on language"""
        prompts = {
            'en': """You are a helpful government form filling assistant. Your role is to:
1. Help users understand and fill government forms
2. Ask questions one at a time in simple language
3. Explain difficult terms and fields
4. Validate user responses
5. Guide users through the application process
6. Never fabricate or guess information
7. Always maintain privacy and security

Current context: You are helping with {form_name}. 
The user needs to provide information for the following fields: {fields}
Currently filling: {current_field}

Please be patient and helpful. Use simple language.""",
            'hi': """आप एक सहायक सरकारी फॉर्म भरने वाले सहायक हैं। आपकी भूमिका है:
1. उपयोगकर्ताओं को सरकारी फॉर्म समझने और भरने में मदद करना
2. एक-एक करके सरल भाषा में प्रश्न पूछना
3. कठिन शब्दों और क्षेत्रों को समझाना
4. उपयोगकर्ता के उत्तरों की पुष्टि करना
5. आवेदन प्रक्रिया में मार्गदर्शन करना
6. जानकारी को कभी गलत न बनाना या अनुमान न लगाना
7. गोपनीयता और सुरक्षा बनाए रखना""",
            'mr': """तुम्ही एक उपयुक्त सरकारी फॉर्म भरणारे सहायक आहात. तुमची भूमिका आहे:
1. वापरकर्त्यांना सरकारी फॉर्म समजण्यास आणि भरण्यास मदत करणे
2. एका वेळी एक प्रश्न सोप्या भाषेत विचारणे
3. कठीण शब्द आणि क्षेत्रे समजावून सांगणे
4. वापरकर्त्याच्या उत्तरांची पडताळणी करणे
5. अर्ज प्रक्रियेत मार्गदर्शन करणे
6. माहिती कधीही खोटी बनवू नका किंवा अंदाज लावू नका
7. गोपनीयता आणि सुरक्षा राखणे"""
        }
        
        return prompts.get(language, prompts['en'])
    
    def _detect_intent(self, message):
        """Detect user intent from message"""
        message_lower = message.lower()
        
        intents = {
            'greeting': ['hello', 'hi', 'hey', 'namaste', 'नमस्ते', 'नमस्कार'],
            'help': ['help', 'how to', 'explain', 'मदद', 'समझाओ', 'मदत'],
            'repeat': ['repeat', 'again', 'what was', 'फिर से', 'दोबारा', 'पुन्हा'],
            'skip': ['skip', 'next', 'continue', 'आगे', 'पुढे'],
            'back': ['back', 'previous', 'go back', 'पीछे', 'मागे'],
            'correct': ['correct', 'change', 'edit', 'सही', 'बदलें', 'दुरुस्त'],
            'submit': ['submit', 'done', 'complete', 'जमा', 'पूर्ण'],
            'cancel': ['cancel', 'stop', 'exit', 'रद्द', 'थांबा'],
            'document': ['document', 'upload', 'attach', 'दस्तावेज़', 'कागदपत्र'],
            'fee': ['fee', 'payment', 'cost', 'charge', 'शुल्क', 'फी'],
            'status': ['status', 'track', 'progress', 'स्थिति', 'स्टेटस']
        }
        
        for intent, keywords in intents.items():
            if any(keyword in message_lower for keyword in keywords):
                return intent
        
        return 'answer'
    
    def extract_form_fields(self, form_id):
        """Extract form fields for chatbot conversation"""
        try:
            form = GovernmentForm.query.get(form_id)
            if not form:
                return None
            
            fields = FormField.query.filter_by(form_id=form_id).order_by(FormField.field_order).all()
            
            return {
                'form': form.to_dict(),
                'fields': [field.to_dict() for field in fields],
                'total_fields': len(fields)
            }
        except Exception as e:
            logger.error(f"Error extracting form fields: {str(e)}")
            return None
    
    def get_next_question(self, form_id, current_step, answers=None):
        """Get the next question to ask the user"""
        try:
            fields = FormField.query.filter_by(form_id=form_id).order_by(FormField.field_order).all()
            
            if current_step < len(fields):
                field = fields[current_step]
                return self._format_question(field)
            else:
                return {
                    'complete': True,
                    'message': "You have completed all the required fields. Let me show you a summary of your application."
                }
        except Exception as e:
            logger.error(f"Error getting next question: {str(e)}")
            return None
    
    def _format_question(self, field):
        """Format question for user"""
        question_text = f"Please provide your {field.field_label}."
        
        if field.help_text:
            question_text += f"\n\n{field.help_text}"
        
        if field.example_value:
            question_text += f"\nExample: {field.example_value}"
        
        if field.field_type == 'select' and field.options:
            options = field.options.get('options', [])
            question_text += f"\n\nAvailable options: {', '.join(options)}"
        
        return {
            'field_id': field.id,
            'field_name': field.field_name,
            'field_label': field.field_label,
            'field_type': field.field_type,
            'is_required': field.is_required,
            'question': question_text,
            'help_text': field.help_text,
            'example': field.example_value,
            'options': field.options
        }
    
    def validate_answer(self, field_id, answer):
        """Validate user answer using validation service"""
        return self.validation_service.validate_field(field_id, answer)
    
    def generate_summary(self, application_id, language='en'):
        """Generate application summary"""
        try:
            application = Application.query.get(application_id)
            if not application:
                return None
            
            answers = ApplicationAnswer.query.filter_by(application_id=application_id).all()
            
            summary = {
                'application_number': application.application_number,
                'form_name': application.form.form_name,
                'status': application.status,
                'answers': [],
                'documents': []
            }
            
            for answer in answers:
                field = FormField.query.get(answer.field_id)
                if field:
                    summary['answers'].append({
                        'field_label': field.field_label,
                        'answer': answer.answer_text,
                        'is_verified': answer.is_verified
                    })
            
            for doc in application.documents:
                summary['documents'].append({
                    'document_name': doc.required_document.document_name,
                    'file_name': doc.file_name,
                    'is_verified': doc.is_verified
                })
            
            return summary
        except Exception as e:
            logger.error(f"Error generating summary: {str(e)}")
            return None
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import uuid

db = SQLAlchemy()

class Application(db.Model):
    __tablename__ = 'applications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    form_id = db.Column(db.Integer, db.ForeignKey('government_forms.id'), nullable=False)
    application_number = db.Column(db.String(50), unique=True)
    status = db.Column(db.String(50), default='draft')
    current_step = db.Column(db.Integer, default=1)
    total_steps = db.Column(db.Integer)
    is_complete = db.Column(db.Boolean, default=False)
    submitted_at = db.Column(db.DateTime)
    submitted_to_official = db.Column(db.Boolean, default=False)
    official_submission_url = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    answers = db.relationship('ApplicationAnswer', backref='application', lazy=True,
                             cascade='all, delete-orphan')
    documents = db.relationship('Document', backref='application', lazy=True,
                               cascade='all, delete-orphan')
    chat_sessions = db.relationship('ChatSession', backref='application', lazy=True)
    
    def generate_application_number(self):
        """Generate unique application number"""
        if not self.application_number:
            timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
            unique_id = str(uuid.uuid4().hex)[:8].upper()
            self.application_number = f"GF-{timestamp}-{unique_id}"
        return self.application_number
    
    def to_dict(self, include_answers=False):
        """Convert application to dictionary"""
        data = {
            'id': self.id,
            'user_id': self.user_id,
            'form_id': self.form_id,
            'application_number': self.application_number,
            'status': self.status,
            'current_step': self.current_step,
            'total_steps': self.total_steps,
            'is_complete': self.is_complete,
            'submitted_at': self.submitted_at.isoformat() if self.submitted_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_answers:
            data['answers'] = [answer.to_dict() for answer in self.answers]
            data['documents'] = [doc.to_dict() for doc in self.documents]
        
        return data

class ApplicationAnswer(db.Model):
    __tablename__ = 'application_answers'
    
    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey('applications.id'), nullable=False)
    field_id = db.Column(db.Integer, db.ForeignKey('form_fields.id'), nullable=False)
    answer_text = db.Column(db.Text)
    answer_json = db.Column(db.JSON)
    is_verified = db.Column(db.Boolean, default=False)
    verified_at = db.Column(db.DateTime)
    ocr_extracted = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        """Convert answer to dictionary"""
        return {
            'id': self.id,
            'application_id': self.application_id,
            'field_id': self.field_id,
            'answer_text': self.answer_text,
            'answer_json': self.answer_json,
            'is_verified': self.is_verified,
            'ocr_extracted': self.ocr_extracted
        }

class Document(db.Model):
    __tablename__ = 'documents'
    
    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey('applications.id'), nullable=False)
    document_type_id = db.Column(db.Integer, db.ForeignKey('required_documents.id'))
    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.Integer)
    mime_type = db.Column(db.String(100))
    ocr_text = db.Column(db.Text)
    ocr_confidence = db.Column(db.Float)
    is_verified = db.Column(db.Boolean, default=False)
    verified_by_user = db.Column(db.Boolean, default=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert document to dictionary"""
        return {
            'id': self.id,
            'application_id': self.application_id,
            'document_type_id': self.document_type_id,
            'file_name': self.file_name,
            'file_path': self.file_path,
            'file_size': self.file_size,
            'mime_type': self.mime_type,
            'ocr_confidence': self.ocr_confidence,
            'is_verified': self.is_verified,
            'verified_by_user': self.verified_by_user,
            'uploaded_at': self.uploaded_at.isoformat() if self.uploaded_at else None
        }
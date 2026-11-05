from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class GovernmentForm(db.Model):
    __tablename__ = 'government_forms'
    
    id = db.Column(db.Integer, primary_key=True)
    form_code = db.Column(db.String(20), unique=True, nullable=False)
    form_name = db.Column(db.String(200), nullable=False)
    form_name_hi = db.Column(db.String(200))
    form_name_mr = db.Column(db.String(200))
    department = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    description_hi = db.Column(db.Text)
    description_mr = db.Column(db.Text)
    official_website = db.Column(db.String(500))
    submission_instructions = db.Column(db.Text)
    fee_amount = db.Column(db.Numeric(10, 2), default=0.00)
    fee_description = db.Column(db.Text)
    processing_time = db.Column(db.String(100))
    validity_period = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    requires_payment = db.Column(db.Boolean, default=False)
    created_by = db.Column(db.Integer, db.ForeignKey('admins.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    fields = db.relationship('FormField', backref='form', lazy=True, 
                            cascade='all, delete-orphan')
    documents = db.relationship('RequiredDocument', backref='form', lazy=True,
                               cascade='all, delete-orphan')
    applications = db.relationship('Application', backref='form', lazy=True)
    
    def to_dict(self, include_fields=False):
        """Convert form to dictionary"""
        data = {
            'id': self.id,
            'form_code': self.form_code,
            'form_name': self.form_name,
            'department': self.department,
            'category': self.category,
            'description': self.description,
            'official_website': self.official_website,
            'fee_amount': float(self.fee_amount) if self.fee_amount else 0,
            'requires_payment': self.requires_payment,
            'processing_time': self.processing_time,
            'validity_period': self.validity_period,
            'is_active': self.is_active
        }
        
        if include_fields:
            data['fields'] = [field.to_dict() for field in sorted(self.fields, 
                                                                 key=lambda x: x.field_order)]
            data['documents'] = [doc.to_dict() for doc in self.documents]
        
        return data

class FormField(db.Model):
    __tablename__ = 'form_fields'
    
    id = db.Column(db.Integer, primary_key=True)
    form_id = db.Column(db.Integer, db.ForeignKey('government_forms.id'), nullable=False)
    field_name = db.Column(db.String(100), nullable=False)
    field_label = db.Column(db.String(200), nullable=False)
    field_label_hi = db.Column(db.String(200))
    field_label_mr = db.Column(db.String(200))
    field_type = db.Column(db.String(50), nullable=False)
    is_required = db.Column(db.Boolean, default=True)
    field_order = db.Column(db.Integer, nullable=False)
    placeholder = db.Column(db.String(200))
    help_text = db.Column(db.Text)
    help_text_hi = db.Column(db.Text)
    help_text_mr = db.Column(db.Text)
    example_value = db.Column(db.String(200))
    validation_rules = db.Column(db.JSON)
    options = db.Column(db.JSON)
    field_group = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        """Convert field to dictionary"""
        return {
            'id': self.id,
            'field_name': self.field_name,
            'field_label': self.field_label,
            'field_type': self.field_type,
            'is_required': self.is_required,
            'field_order': self.field_order,
            'placeholder': self.placeholder,
            'help_text': self.help_text,
            'example_value': self.example_value,
            'validation_rules': self.validation_rules,
            'options': self.options,
            'field_group': self.field_group
        }

class RequiredDocument(db.Model):
    __tablename__ = 'required_documents'
    
    id = db.Column(db.Integer, primary_key=True)
    form_id = db.Column(db.Integer, db.ForeignKey('government_forms.id'), nullable=False)
    document_name = db.Column(db.String(200), nullable=False)
    document_type = db.Column(db.String(100))
    is_required = db.Column(db.Boolean, default=True)
    description = db.Column(db.Text)
    max_size_mb = db.Column(db.Integer, default=5)
    allowed_formats = db.Column(db.String(200), default='pdf,jpg,jpeg,png')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert document to dictionary"""
        return {
            'id': self.id,
            'document_name': self.document_name,
            'document_type': self.document_type,
            'is_required': self.is_required,
            'description': self.description,
            'max_size_mb': self.max_size_mb,
            'allowed_formats': self.allowed_formats
        }
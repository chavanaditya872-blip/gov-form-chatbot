"""
Validation tests for GovForm Assistant.
Tests all field validation types and rules.
"""

import pytest
from services.validation_service import ValidationService
from models import db
from models.form import FormField, GovernmentForm

@pytest.fixture
def validation_service():
    """Create validation service instance."""
    return ValidationService()

@pytest.fixture
def test_fields(app):
    """Create test fields for validation."""
    with app.app_context():
        form = GovernmentForm(
            form_code='VAL-001',
            form_name='Validation Test Form',
            department='Test',
            category='Test'
        )
        db.session.add(form)
        db.session.commit()
        
        fields = [
            FormField(
                form_id=form.id, field_name='text_field', 
                field_label='Text Field', field_type='text',
                is_required=True, field_order=1,
                validation_rules={'min_length': 3, 'max_length': 50}
            ),
            FormField(
                form_id=form.id, field_name='email_field',
                field_label='Email Field', field_type='email',
                is_required=True, field_order=2
            ),
            FormField(
                form_id=form.id, field_name='date_field',
                field_label='Date Field', field_type='date',
                is_required=True, field_order=3,
                validation_rules={'min_age': 18}
            ),
            FormField(
                form_id=form.id, field_name='phone_field',
                field_label='Phone Field', field_type='phone',
                is_required=True, field_order=4
            ),
            FormField(
                form_id=form.id, field_name='pincode_field',
                field_label='PIN Code', field_type='pincode',
                is_required=True, field_order=5
            ),
            FormField(
                form_id=form.id, field_name='aadhaar_field',
                field_label='Aadhaar', field_type='aadhaar',
                is_required=True, field_order=6
            ),
            FormField(
                form_id=form.id, field_name='pan_field',
                field_label='PAN', field_type='pan',
                is_required=True, field_order=7
            ),
        ]
        
        for field in fields:
            db.session.add(field)
        db.session.commit()
        
        return fields

class TestTextValidation:
    """Test text field validation."""
    
    def test_valid_text(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[0].id, 'John Doe')
        assert result['valid']
    
    def test_text_too_short(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[0].id, 'Jo')
        assert not result['valid']
    
    def test_text_too_long(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[0].id, 'A' * 51)
        assert not result['valid']
    
    def test_text_with_special_chars(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[0].id, 'John@123')
        assert not result['valid']
    
    def test_empty_required_text(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[0].id, '')
        assert not result['valid']

class TestEmailValidation:
    """Test email validation."""
    
    def test_valid_email(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[1].id, 'john@example.com')
        assert result['valid']
    
    def test_invalid_email_no_at(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[1].id, 'johnexample.com')
        assert not result['valid']
    
    def test_invalid_email_no_domain(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[1].id, 'john@')
        assert not result['valid']
    
    def test_email_with_spaces(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[1].id, 'john @example.com')
        assert not result['valid']

class TestDateValidation:
    """Test date validation."""
    
    def test_valid_date(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[2].id, '01/01/2000')
        assert result['valid']
    
    def test_invalid_date_format(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[2].id, '2000/01/01')
        assert not result['valid']
    
    def test_future_date(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[2].id, '01/01/2030')
        assert not result['valid']
    
    def test_underage(self, validation_service, test_fields):
        # Current date minus 10 years
        result = validation_service.validate_field(test_fields[2].id, '01/01/2015')
        assert not result['valid']
    
    def test_invalid_date(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[2].id, '31/02/2000')
        assert not result['valid']

class TestPhoneValidation:
    """Test phone validation."""
    
    def test_valid_phone(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[3].id, '9876543210')
        assert result['valid']
    
    def test_phone_with_country_code(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[3].id, '+919876543210')
        assert result['valid']
    
    def test_invalid_phone_short(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[3].id, '12345')
        assert not result['valid']
    
    def test_phone_with_letters(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[3].id, '987654321A')
        assert not result['valid']
    
    def test_phone_starting_with_0(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[3].id, '0876543210')
        assert not result['valid']

class TestPincodeValidation:
    """Test PIN code validation."""
    
    def test_valid_pincode(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[4].id, '411001')
        assert result['valid']
    
    def test_invalid_pincode_short(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[4].id, '41101')
        assert not result['valid']
    
    def test_invalid_pincode_starting_with_0(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[4].id, '011001')
        assert not result['valid']
    
    def test_pincode_with_letters(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[4].id, '41100A')
        assert not result['valid']

class TestAadhaarValidation:
    """Test Aadhaar validation."""
    
    def test_valid_aadhaar(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[5].id, '234567890123')
        assert result['valid']
    
    def test_aadhaar_starting_with_0(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[5].id, '034567890123')
        assert not result['valid']
    
    def test_aadhaar_starting_with_1(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[5].id, '134567890123')
        assert not result['valid']
    
    def test_invalid_aadhaar_length(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[5].id, '23456789012')
        assert not result['valid']
    
    def test_aadhaar_with_spaces(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[5].id, '2345 6789 0123')
        assert result['valid']

class TestPANValidation:
    """Test PAN validation."""
    
    def test_valid_pan(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[6].id, 'ABCDE1234F')
        assert result['valid']
    
    def test_pan_lowercase(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[6].id, 'abcde1234f')
        assert result['valid']  # Should be case insensitive
    
    def test_invalid_pan_length(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[6].id, 'ABCDE1234')
        assert not result['valid']
    
    def test_invalid_pan_format(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[6].id, '12345ABCDE')
        assert not result['valid']
    
    def test_pan_with_special_chars(self, validation_service, test_fields):
        result = validation_service.validate_field(test_fields[6].id, 'ABCDE@123F')
        assert not result['valid']
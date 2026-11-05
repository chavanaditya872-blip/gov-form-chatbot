import re
import json
from datetime import datetime
from models.form import FormField
import phonenumbers
import logging

logger = logging.getLogger(__name__)

class ValidationService:
    def __init__(self):
        self.validators = {
            'text': self.validate_text,
            'email': self.validate_email,
            'date': self.validate_date,
            'number': self.validate_number,
            'textarea': self.validate_textarea,
            'select': self.validate_select,
            'radio': self.validate_radio,
            'checkbox': self.validate_checkbox,
            'file': self.validate_file,
            'phone': self.validate_phone,
            'address': self.validate_address,
            'pincode': self.validate_pincode,
            'aadhaar': self.validate_aadhaar,
            'pan': self.validate_pan
        }
    
    def validate_field(self, field_id, answer):
        """Validate a field answer"""
        try:
            field = FormField.query.get(field_id)
            if not field:
                return {'valid': False, 'error': 'Field not found'}
            
            # Check if required
            if field.is_required and not answer:
                return {
                    'valid': False,
                    'error': f'{field.field_label} is required. Please provide this information.'
                }
            
            # If not required and empty, return valid
            if not field.is_required and not answer:
                return {'valid': True}
            
            # Get validator
            validator = self.validators.get(field.field_type)
            if validator:
                result = validator(answer, field.validation_rules)
                if not result['valid']:
                    return result
            
            return {'valid': True}
        except Exception as e:
            logger.error(f"Error validating field {field_id}: {str(e)}")
            return {'valid': False, 'error': 'Validation error occurred'}
    
    def validate_text(self, value, rules=None):
        """Validate text field"""
        if not isinstance(value, str):
            return {'valid': False, 'error': 'Value must be text'}
        
        value = value.strip()
        
        if rules:
            min_length = rules.get('min_length')
            max_length = rules.get('max_length')
            pattern = rules.get('pattern')
            
            if min_length and len(value) < min_length:
                return {'valid': False, 'error': f'Minimum {min_length} characters required'}
            
            if max_length and len(value) > max_length:
                return {'valid': False, 'error': f'Maximum {max_length} characters allowed'}
            
            if pattern:
                if not re.match(pattern, value):
                    return {'valid': False, 'error': 'Invalid format. Only letters and spaces are allowed.'}
        
        return {'valid': True}
    
    def validate_email(self, value, rules=None):
        """Validate email address"""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        if not re.match(email_pattern, value):
            return {'valid': False, 'error': 'Invalid email address. Please enter a valid email.'}
        
        return {'valid': True}
    
    def validate_date(self, value, rules=None):
        """Validate date"""
        try:
            # Try different date formats
            date_formats = ['%d/%m/%Y', '%d-%m-%Y', '%Y-%m-%d']
            
            parsed_date = None
            for fmt in date_formats:
                try:
                    parsed_date = datetime.strptime(value, fmt)
                    break
                except ValueError:
                    continue
            
            if not parsed_date:
                return {'valid': False, 'error': 'Invalid date format. Please use DD/MM/YYYY format.'}
            
            # Check if date is not in future
            if parsed_date > datetime.now():
                return {'valid': False, 'error': 'Date cannot be in the future.'}
            
            # Check minimum age if specified
            if rules and rules.get('min_age'):
                min_age = rules.get('min_age')
                today = datetime.now()
                age = today.year - parsed_date.year - ((today.month, today.day) < (parsed_date.month, parsed_date.day))
                
                if age < min_age:
                    return {'valid': False, 'error': f'You must be at least {min_age} years old.'}
            
            return {'valid': True}
        except Exception as e:
            return {'valid': False, 'error': 'Invalid date format. Please use DD/MM/YYYY format.'}
    
    def validate_number(self, value, rules=None):
        """Validate number"""
        try:
            num = float(value)
            
            if rules:
                min_value = rules.get('min_value')
                max_value = rules.get('max_value')
                
                if min_value is not None and num < min_value:
                    return {'valid': False, 'error': f'Value must be at least {min_value}'}
                
                if max_value is not None and num > max_value:
                    return {'valid': False, 'error': f'Value must not exceed {max_value}'}
            
            return {'valid': True}
        except ValueError:
            return {'valid': False, 'error': 'Invalid number. Please enter a valid number.'}
    
    def validate_textarea(self, value, rules=None):
        """Validate textarea"""
        return self.validate_text(value, rules)
    
    def validate_select(self, value, rules=None):
        """Validate select field"""
        if rules and rules.get('options'):
            if value not in rules['options']:
                return {'valid': False, 'error': 'Invalid selection. Please choose from the available options.'}
        
        return {'valid': True}
    
    def validate_radio(self, value, rules=None):
        """Validate radio button"""
        return self.validate_select(value, rules)
    
    def validate_checkbox(self, value, rules=None):
        """Validate checkbox"""
        if not isinstance(value, (list, str)):
            return {'valid': False, 'error': 'Invalid checkbox value'}
        
        return {'valid': True}
    
    def validate_file(self, value, rules=None):
        """Validate file upload"""
        if not value:
            return {'valid': False, 'error': 'File is required'}
        
        # Check file size (value should contain file info)
        if isinstance(value, dict):
            max_size = rules.get('max_size_mb', 5) if rules else 5
            file_size = value.get('size', 0)
            
            if file_size > max_size * 1024 * 1024:
                return {'valid': False, 'error': f'File size must not exceed {max_size}MB'}
            
            allowed_formats = rules.get('allowed_formats', ['pdf', 'jpg', 'jpeg', 'png'])
            file_extension = value.get('filename', '').split('.')[-1].lower()
            
            if file_extension not in allowed_formats:
                return {'valid': False, 'error': f'Invalid file format. Allowed formats: {", ".join(allowed_formats)}'}
        
        return {'valid': True}
    
    def validate_phone(self, value, rules=None):
        """Validate phone number"""
        # Clean the phone number
        cleaned = re.sub(r'[\s\-\(\)]', '', value)
        
        try:
            # Parse with phonenumbers library
            phone_number = phonenumbers.parse(cleaned, 'IN')
            
            if not phonenumbers.is_valid_number(phone_number):
                return {'valid': False, 'error': 'Invalid mobile number. Please enter a valid 10-digit mobile number.'}
            
            # Check if it's a mobile number
            if phonenumbers.number_type(phone_number) not in [
                phonenumbers.PhoneNumberType.MOBILE,
                phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE
            ]:
                return {'valid': False, 'error': 'Please enter a valid mobile number.'}
            
            return {'valid': True}
        except phonenumbers.NumberParseException:
            return {'valid': False, 'error': 'Invalid mobile number. Please enter a valid 10-digit mobile number.'}
    
    def validate_address(self, value, rules=None):
        """Validate address"""
        return self.validate_textarea(value, rules)
    
    def validate_pincode(self, value, rules=None):
        """Validate PIN code"""
        pincode_pattern = r'^[1-9][0-9]{5}$'
        
        if not re.match(pincode_pattern, value):
            return {'valid': False, 'error': 'Invalid PIN code. Please enter a valid 6-digit PIN code.'}
        
        return {'valid': True}
    
    def validate_aadhaar(self, value, rules=None):
        """Validate Aadhaar number"""
        # Remove spaces
        cleaned = re.sub(r'\s', '', value)
        
        # Aadhaar is 12 digits
        aadhaar_pattern = r'^[2-9][0-9]{11}$'
        
        if not re.match(aadhaar_pattern, cleaned):
            return {'valid': False, 'error': 'Invalid Aadhaar number. Please enter a valid 12-digit Aadhaar number.'}
        
        # Verify with Verhoeff algorithm
        if not self._verhoeff_check(cleaned):
            return {'valid': False, 'error': 'Invalid Aadhaar number. Please check and enter again.'}
        
        return {'valid': True}
    
    def validate_pan(self, value, rules=None):
        """Validate PAN card number"""
        # PAN format: 5 letters + 4 numbers + 1 letter
        pan_pattern = r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$'
        
        value = value.upper().strip()
        
        if not re.match(pan_pattern, value):
            return {'valid': False, 'error': 'Invalid PAN number. Please enter a valid PAN in format: ABCDE1234F'}
        
        return {'valid': True}
    
    def _verhoeff_check(self, number):
        """Verhoeff algorithm for Aadhaar validation"""
        # Verhoeff algorithm implementation
        d = [
            [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
            [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
            [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
            [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
            [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
            [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
            [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
            [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
            [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
            [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]
        ]
        
        p = [
            [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
            [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
            [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
            [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
            [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
            [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
            [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
            [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]
        ]
        
        c = 0
        for i, digit in enumerate(reversed(number)):
            c = d[c][p[(i + 1) % 8][int(digit)]]
        
        return c == 0
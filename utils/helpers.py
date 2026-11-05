"""
Helper functions for GovForm Assistant application.
Contains utility functions for common operations.
"""

import os
import re
import json
import uuid
import hashlib
import random
import string
import qrcode
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Tuple, Union
from pathlib import Path
from io import BytesIO
import base64
from config import Config

class Helpers:
    """Helper utility class."""
    
    @staticmethod
    def generate_unique_id(prefix: str = '') -> str:
        """
        Generate unique ID with optional prefix.
        
        Args:
            prefix: Prefix for the ID
            
        Returns:
            str: Unique ID
        """
        timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S%f')
        random_part = uuid.uuid4().hex[:8]
        return f"{prefix}{timestamp}{random_part}"
    
    @staticmethod
    def generate_application_number(form_code: str) -> str:
        """
        Generate application number.
        
        Args:
            form_code: Form code
            
        Returns:
            str: Application number
        """
        timestamp = datetime.utcnow().strftime('%Y%m%d')
        random_part = ''.join(random.choices(string.digits, k=6))
        return f"{form_code}-{timestamp}-{random_part}"
    
    @staticmethod
    def format_date(date_obj: Union[datetime, date, str], output_format: str = '%d/%m/%Y') -> str:
        """
        Format date to string.
        
        Args:
            date_obj: Date object or string
            output_format: Output format
            
        Returns:
            str: Formatted date string
        """
        if isinstance(date_obj, str):
            # Try parsing string
            for fmt in ['%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%m/%d/%Y']:
                try:
                    date_obj = datetime.strptime(date_obj, fmt)
                    break
                except ValueError:
                    continue
        
        if isinstance(date_obj, (datetime, date)):
            return date_obj.strftime(output_format)
        
        return str(date_obj)
    
    @staticmethod
    def parse_date_string(date_str: str) -> Optional[datetime]:
        """
        Parse date string to datetime object.
        
        Args:
            date_str: Date string
            
        Returns:
            Optional[datetime]: Parsed date or None
        """
        formats = [
            '%Y-%m-%d',
            '%d/%m/%Y',
            '%d-%m-%Y',
            '%m/%d/%Y',
            '%Y/%m/%d',
            '%d.%m.%Y',
            '%b %d, %Y',
            '%B %d, %Y'
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt)
            except ValueError:
                continue
        
        return None
    
    @staticmethod
    def format_currency(amount: Union[int, float, str], currency: str = 'INR') -> str:
        """
        Format currency amount.
        
        Args:
            amount: Amount to format
            currency: Currency code
            
        Returns:
            str: Formatted currency string
        """
        try:
            amount = float(amount)
            
            if currency == 'INR':
                # Indian currency format (e.g., ₹1,23,456.78)
                amount_str = f"{amount:,.2f}"
                # Convert to Indian format
                parts = amount_str.split('.')
                whole = parts[0]
                decimal = parts[1] if len(parts) > 1 else '00'
                
                if len(whole) > 3:
                    last_three = whole[-3:]
                    rest = whole[:-3]
                    # Add commas in Indian format
                    if rest:
                        rest = re.sub(r'(\d+)(\d{2})', r'\1,\2', rest)
                        whole = f"{rest},{last_three}"
                
                return f"₹{whole}.{decimal}"
            else:
                # Standard format
                return f"{currency} {amount:,.2f}"
        except (ValueError, TypeError):
            return f"{currency} 0.00"
    
    @staticmethod
    def format_phone_number(phone: str, country_code: str = '+91') -> str:
        """
        Format phone number.
        
        Args:
            phone: Phone number
            country_code: Country code
            
        Returns:
            str: Formatted phone number
        """
        # Remove all non-digit characters
        digits = re.sub(r'\D', '', phone)
        
        # Remove leading zeros
        digits = digits.lstrip('0')
        
        if len(digits) == 10:
            return f"{country_code} {digits[:5]} {digits[5:]}"
        elif len(digits) == 12 and digits.startswith('91'):
            return f"+91 {digits[2:7]} {digits[7:]}"
        else:
            return phone
    
    @staticmethod
    def validate_file_extension(filename: str, allowed_extensions: Optional[List[str]] = None) -> bool:
        """
        Validate file extension.
        
        Args:
            filename: File name
            allowed_extensions: List of allowed extensions
            
        Returns:
            bool: True if valid
        """
        if allowed_extensions is None:
            allowed_extensions = Config.ALLOWED_EXTENSIONS
        
        extension = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
        return extension in allowed_extensions
    
    @staticmethod
    def get_file_extension(filename: str) -> str:
        """
        Get file extension.
        
        Args:
            filename: File name
            
        Returns:
            str: File extension
        """
        return filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    
    @staticmethod
    def human_readable_size(size_bytes: int) -> str:
        """
        Convert bytes to human readable size.
        
        Args:
            size_bytes: Size in bytes
            
        Returns:
            str: Human readable size
        """
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} PB"
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """
        Sanitize filename for safe storage.
        
        Args:
            filename: Original filename
            
        Returns:
            str: Sanitized filename
        """
        # Remove path separators
        filename = os.path.basename(filename)
        
        # Remove special characters
        filename = re.sub(r'[^\w\-_. ]', '', filename)
        
        # Replace spaces with underscores
        filename = filename.replace(' ', '_')
        
        # Limit length
        if len(filename) > 255:
            name, ext = os.path.splitext(filename)
            filename = name[:250] + ext
        
        return filename
    
    @staticmethod
    def create_directory(directory_path: str) -> bool:
        """
        Create directory if it doesn't exist.
        
        Args:
            directory_path: Directory path
            
        Returns:
            bool: True if directory exists or created
        """
        try:
            Path(directory_path).mkdir(parents=True, exist_ok=True)
            return True
        except Exception:
            return False
    
    @staticmethod
    def get_client_ip(request) -> str:
        """
        Get client IP address from request.
        
        Args:
            request: Flask request object
            
        Returns:
            str: Client IP address
        """
        # Check for proxy headers
        if request.headers.get('X-Forwarded-For'):
            return request.headers.get('X-Forwarded-For').split(',')[0].strip()
        elif request.headers.get('X-Real-IP'):
            return request.headers.get('X-Real-IP')
        else:
            return request.remote_addr or '0.0.0.0'
    
    @staticmethod
    def generate_qr_code(data: str, box_size: int = 10, border: int = 4) -> str:
        """
        Generate QR code as base64 string.
        
        Args:
            data: Data to encode
            box_size: QR code box size
            border: QR code border width
            
        Returns:
            str: Base64 encoded QR code image
        """
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=box_size,
            border=border
        )
        qr.add_data(data)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        
        buffered = BytesIO()
        img.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode()
        
        return f"data:image/png;base64,{img_str}"
    
    @staticmethod
    def mask_sensitive_data(data: str, visible_chars: int = 2) -> str:
        """
        Mask sensitive data.
        
        Args:
            data: Data to mask
            visible_chars: Number of visible characters at start and end
            
        Returns:
            str: Masked data
        """
        if not data:
            return ''
        
        if len(data) <= visible_chars * 2:
            return '*' * len(data)
        
        if '@' in data:  # Email
            parts = data.split('@')
            username = parts[0]
            domain = parts[1] if len(parts) > 1 else ''
            
            if len(username) > visible_chars:
                masked_username = username[:visible_chars] + '*' * (len(username) - visible_chars)
            else:
                masked_username = username[0] + '*'
            
            return f"{masked_username}@{domain}"
        
        return data[:visible_chars] + '*' * (len(data) - 2 * visible_chars) + data[-visible_chars:]
    
    @staticmethod
    def calculate_age(birth_date: Union[datetime, date, str]) -> int:
        """
        Calculate age from birth date.
        
        Args:
            birth_date: Birth date
            
        Returns:
            int: Age in years
        """
        if isinstance(birth_date, str):
            birth_date = Helpers.parse_date_string(birth_date)
        
        if not birth_date:
            return 0
        
        today = date.today()
        return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
    
    @staticmethod
    def validate_url(url: str) -> bool:
        """
        Validate URL format.
        
        Args:
            url: URL to validate
            
        Returns:
            bool: True if valid
        """
        url_pattern = re.compile(
            r'^(?:http|https)://'  # Protocol
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # Domain
            r'localhost|'  # localhost
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # IP
            r'(?::\d+)?'  # Port
            r'(?:/?|[/?]\S+)$',
            re.IGNORECASE
        )
        return bool(url_pattern.match(url))
    
    @staticmethod
    def paginate_results(items: List[Any], page: int = 1, per_page: int = 10) -> Dict[str, Any]:
        """
        Paginate list of items.
        
        Args:
            items: List of items
            page: Page number
            per_page: Items per page
            
        Returns:
            Dict[str, Any]: Pagination result
        """
        total_items = len(items)
        total_pages = max(1, (total_items + per_page - 1) // per_page)
        
        page = min(max(1, page), total_pages)
        
        start_idx = (page - 1) * per_page
        end_idx = min(start_idx + per_page, total_items)
        
        return {
            'items': items[start_idx:end_idx],
            'pagination': {
                'current_page': page,
                'per_page': per_page,
                'total_items': total_items,
                'total_pages': total_pages,
                'has_next': page < total_pages,
                'has_previous': page > 1
            }
        }
    
    @staticmethod
    def generate_hash(data: str, algorithm: str = 'sha256') -> str:
        """
        Generate hash of data.
        
        Args:
            data: Data to hash
            algorithm: Hash algorithm
            
        Returns:
            str: Hash value
        """
        hash_func = hashlib.new(algorithm)
        hash_func.update(data.encode('utf-8'))
        return hash_func.hexdigest()
    
    @staticmethod
    def is_valid_json(data: str) -> bool:
        """
        Check if string is valid JSON.
        
        Args:
            data: String to check
            
        Returns:
            bool: True if valid JSON
        """
        try:
            json.loads(data)
            return True
        except (json.JSONDecodeError, TypeError):
            return False
    
    @staticmethod
    def flatten_dict(d: Dict, parent_key: str = '', sep: str = '_') -> Dict:
        """
        Flatten nested dictionary.
        
        Args:
            d: Dictionary to flatten
            parent_key: Parent key
            sep: Separator
            
        Returns:
            Dict: Flattened dictionary
        """
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(Helpers.flatten_dict(v, new_key, sep).items())
            else:
                items.append((new_key, v))
        return dict(items)
    
    @staticmethod
    def unflatten_dict(d: Dict, sep: str = '_') -> Dict:
        """
        Unflatten dictionary.
        
        Args:
            d: Dictionary to unflatten
            sep: Separator
            
        Returns:
            Dict: Nested dictionary
        """
        result = {}
        for key, value in d.items():
            parts = key.split(sep)
            current = result
            for part in parts[:-1]:
                if part not in current:
                    current[part] = {}
                current = current[part]
            current[parts[-1]] = value
        return result
    
    @staticmethod
    def chunk_list(lst: List[Any], chunk_size: int) -> List[List[Any]]:
        """
        Split list into chunks.
        
        Args:
            lst: List to split
            chunk_size: Chunk size
            
        Returns:
            List[List[Any]]: List of chunks
        """
        return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]
    
    @staticmethod
    def retry_on_failure(func, max_retries: int = 3, delay: float = 1.0):
        """
        Retry function on failure.
        
        Args:
            func: Function to retry
            max_retries: Maximum retries
            delay: Delay between retries
            
        Returns:
            Any: Function result
        """
        import time
        
        for attempt in range(max_retries):
            try:
                return func()
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                time.sleep(delay * (2 ** attempt))  # Exponential backoff
    
    @staticmethod
    def merge_dicts(*dicts: Dict) -> Dict:
        """
        Merge multiple dictionaries.
        
        Args:
            *dicts: Dictionaries to merge
            
        Returns:
            Dict: Merged dictionary
        """
        result = {}
        for d in dicts:
            if d:
                result.update(d)
        return result
    
    @staticmethod
    def remove_none_values(d: Dict) -> Dict:
        """
        Remove None values from dictionary.
        
        Args:
            d: Dictionary to clean
            
        Returns:
            Dict: Cleaned dictionary
        """
        return {k: v for k, v in d.items() if v is not None}
    
    @staticmethod
    def extract_numbers(text: str) -> List[str]:
        """
        Extract numbers from text.
        
        Args:
            text: Text to extract from
            
        Returns:
            List[str]: Extracted numbers
        """
        return re.findall(r'\d+', text)
    
    @staticmethod
    def normalize_name(name: str) -> str:
        """
        Normalize name.
        
        Args:
            name: Name to normalize
            
        Returns:
            str: Normalized name
        """
        # Convert to title case
        name = name.title()
        
        # Remove extra spaces
        name = re.sub(r'\s+', ' ', name).strip()
        
        return name
    
    @staticmethod
    def generate_otp(length: int = 6) -> str:
        """
        Generate OTP.
        
        Args:
            length: OTP length
            
        Returns:
            str: OTP
        """
        return ''.join(random.choices(string.digits, k=length))
    
    @staticmethod
    def validate_indian_pincode(pincode: str) -> bool:
        """
        Validate Indian PIN code.
        
        Args:
            pincode: PIN code
            
        Returns:
            bool: True if valid
        """
        return bool(re.match(r'^[1-9][0-9]{5}$', pincode))
    
    @staticmethod
    def validate_indian_mobile(mobile: str) -> bool:
        """
        Validate Indian mobile number.
        
        Args:
            mobile: Mobile number
            
        Returns:
            bool: True if valid
        """
        return bool(re.match(r'^[6-9][0-9]{9}$', mobile))
    
    @staticmethod
    def validate_aadhaar(aadhaar: str) -> bool:
        """
        Validate Aadhaar number.
        
        Args:
            aadhaar: Aadhaar number
            
        Returns:
            bool: True if valid
        """
        return bool(re.match(r'^[2-9][0-9]{11}$', aadhaar.replace(' ', '')))
    
    @staticmethod
    def validate_pan(pan: str) -> bool:
        """
        Validate PAN number.
        
        Args:
            pan: PAN number
            
        Returns:
            bool: True if valid
        """
        return bool(re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$', pan.upper()))
    
    @staticmethod
    def get_file_icon(filename: str) -> str:
        """
        Get file icon based on extension.
        
        Args:
            filename: File name
            
        Returns:
            str: File icon
        """
        extension = Helpers.get_file_extension(filename)
        
        icons = {
            'pdf': '📄',
            'jpg': '🖼️',
            'jpeg': '🖼️',
            'png': '🖼️',
            'gif': '🖼️',
            'doc': '📝',
            'docx': '📝',
            'xls': '📊',
            'xlsx': '📊',
            'zip': '📦',
            'txt': '📃'
        }
        
        return icons.get(extension, '📎')
    
    @staticmethod
    def convert_to_indian_number_system(number: int) -> str:
        """
        Convert number to Indian number system format.
        
        Args:
            number: Number to convert
            
        Returns:
            str: Formatted number
        """
        s = str(number)
        if len(s) <= 3:
            return s
        
        # Get last 3 digits
        last_three = s[-3:]
        rest = s[:-3]
        
        # Add commas in Indian format
        if rest:
            # Convert rest to Indian format (2 digits after first comma)
            parts = []
            while len(rest) > 2:
                parts.insert(0, rest[-2:])
                rest = rest[:-2]
            if rest:
                parts.insert(0, rest)
            
            return ','.join(parts) + ',' + last_three
        
        return last_three

# Create a singleton instance
helpers = Helpers()
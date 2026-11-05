"""
Utility package for GovForm Assistant application.
Contains helper functions, security utilities, and logging configuration.
"""

from .security import SecurityUtils
from .logger import LoggerSetup, app_logger, security_logger, audit_logger
from .helpers import (
    Helpers,
    format_date,
    format_currency,
    generate_unique_id,
    validate_file_extension,
    sanitize_input,
    parse_date_string,
    get_client_ip,
    generate_qr_code,
    mask_sensitive_data,
    calculate_age,
    format_phone_number,
    validate_url,
    create_directory,
    get_file_extension,
    human_readable_size,
    paginate_results
)

__all__ = [
    'SecurityUtils',
    'LoggerSetup',
    'app_logger',
    'security_logger',
    'audit_logger',
    'Helpers',
    'format_date',
    'format_currency',
    'generate_unique_id',
    'validate_file_extension',
    'sanitize_input',
    'parse_date_string',
    'get_client_ip',
    'generate_qr_code',
    'mask_sensitive_data',
    'calculate_age',
    'format_phone_number',
    'validate_url',
    'create_directory',
    'get_file_extension',
    'human_readable_size',
    'paginate_results'
]

__version__ = '1.0.0'
__author__ = 'GovForm Assistant Team'
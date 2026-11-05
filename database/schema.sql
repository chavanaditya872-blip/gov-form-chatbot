-- Create Database
CREATE DATABASE IF NOT EXISTS gov_form_chatbot CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE gov_form_chatbot;

-- Users Table
CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    phone_number VARCHAR(15),
    address TEXT,
    city VARCHAR(50),
    state VARCHAR(50),
    pincode VARCHAR(10),
    preferred_language VARCHAR(10) DEFAULT 'en',
    is_active BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    email_verified_at TIMESTAMP NULL,
    last_login TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL,
    INDEX idx_users_email (email),
    INDEX idx_users_username (username)
) ENGINE=InnoDB;

-- Admins Table
CREATE TABLE admins (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    role ENUM('super_admin', 'admin', 'moderator') DEFAULT 'admin',
    is_active BOOLEAN DEFAULT TRUE,
    last_login TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Government Forms Table
CREATE TABLE government_forms (
    id INT PRIMARY KEY AUTO_INCREMENT,
    form_code VARCHAR(20) UNIQUE NOT NULL,
    form_name VARCHAR(200) NOT NULL,
    form_name_hi VARCHAR(200),
    form_name_mr VARCHAR(200),
    department VARCHAR(200) NOT NULL,
    category VARCHAR(100) NOT NULL,
    description TEXT,
    description_hi TEXT,
    description_mr TEXT,
    official_website VARCHAR(500),
    submission_instructions TEXT,
    fee_amount DECIMAL(10,2) DEFAULT 0.00,
    fee_description TEXT,
    processing_time VARCHAR(100),
    validity_period VARCHAR(100),
    is_active BOOLEAN DEFAULT TRUE,
    requires_payment BOOLEAN DEFAULT FALSE,
    created_by INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES admins(id),
    INDEX idx_forms_category (category),
    INDEX idx_forms_department (department)
) ENGINE=InnoDB;

-- Form Fields Table
CREATE TABLE form_fields (
    id INT PRIMARY KEY AUTO_INCREMENT,
    form_id INT NOT NULL,
    field_name VARCHAR(100) NOT NULL,
    field_label VARCHAR(200) NOT NULL,
    field_label_hi VARCHAR(200),
    field_label_mr VARCHAR(200),
    field_type ENUM('text', 'email', 'date', 'number', 'textarea', 'select', 'radio', 'checkbox', 'file', 'phone', 'address', 'pincode', 'aadhaar', 'pan') NOT NULL,
    is_required BOOLEAN DEFAULT TRUE,
    field_order INT NOT NULL,
    placeholder VARCHAR(200),
    help_text TEXT,
    help_text_hi TEXT,
    help_text_mr TEXT,
    example_value VARCHAR(200),
    validation_rules JSON,
    options JSON,
    field_group VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (form_id) REFERENCES government_forms(id) ON DELETE CASCADE,
    INDEX idx_fields_form (form_id),
    INDEX idx_fields_order (field_order)
) ENGINE=InnoDB;

-- Required Documents Table
CREATE TABLE required_documents (
    id INT PRIMARY KEY AUTO_INCREMENT,
    form_id INT NOT NULL,
    document_name VARCHAR(200) NOT NULL,
    document_type VARCHAR(100),
    is_required BOOLEAN DEFAULT TRUE,
    description TEXT,
    max_size_mb INT DEFAULT 5,
    allowed_formats VARCHAR(200) DEFAULT 'pdf,jpg,jpeg,png',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (form_id) REFERENCES government_forms(id) ON DELETE CASCADE,
    INDEX idx_documents_form (form_id)
) ENGINE=InnoDB;

-- Applications Table
CREATE TABLE applications (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    form_id INT NOT NULL,
    application_number VARCHAR(50) UNIQUE,
    status ENUM('draft', 'in_progress', 'pending_review', 'submitted', 'approved', 'rejected', 'cancelled') DEFAULT 'draft',
    current_step INT DEFAULT 1,
    total_steps INT,
    is_complete BOOLEAN DEFAULT FALSE,
    submitted_at TIMESTAMP NULL,
    submitted_to_official BOOLEAN DEFAULT FALSE,
    official_submission_url VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (form_id) REFERENCES government_forms(id),
    INDEX idx_applications_user (user_id),
    INDEX idx_applications_form (form_id),
    INDEX idx_applications_status (status),
    INDEX idx_applications_number (application_number)
) ENGINE=InnoDB;

-- Application Answers Table
CREATE TABLE application_answers (
    id INT PRIMARY KEY AUTO_INCREMENT,
    application_id INT NOT NULL,
    field_id INT NOT NULL,
    answer_text TEXT,
    answer_json JSON,
    is_verified BOOLEAN DEFAULT FALSE,
    verified_at TIMESTAMP NULL,
    ocr_extracted BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (application_id) REFERENCES applications(id) ON DELETE CASCADE,
    FOREIGN KEY (field_id) REFERENCES form_fields(id),
    INDEX idx_answers_application (application_id),
    INDEX idx_answers_field (field_id),
    UNIQUE KEY unique_application_field (application_id, field_id)
) ENGINE=InnoDB;

-- Documents Table
CREATE TABLE documents (
    id INT PRIMARY KEY AUTO_INCREMENT,
    application_id INT NOT NULL,
    document_type_id INT,
    file_name VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    file_size INT,
    mime_type VARCHAR(100),
    ocr_text TEXT,
    ocr_confidence FLOAT,
    is_verified BOOLEAN DEFAULT FALSE,
    verified_by_user BOOLEAN DEFAULT FALSE,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (application_id) REFERENCES applications(id) ON DELETE CASCADE,
    FOREIGN KEY (document_type_id) REFERENCES required_documents(id),
    INDEX idx_documents_application (application_id)
) ENGINE=InnoDB;

-- Chat Sessions Table
CREATE TABLE chat_sessions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    application_id INT,
    form_id INT,
    session_token VARCHAR(100) UNIQUE,
    language VARCHAR(10) DEFAULT 'en',
    is_active BOOLEAN DEFAULT TRUE,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (application_id) REFERENCES applications(id),
    FOREIGN KEY (form_id) REFERENCES government_forms(id),
    INDEX idx_sessions_user (user_id),
    INDEX idx_sessions_token (session_token)
) ENGINE=InnoDB;

-- Chat Messages Table
CREATE TABLE chat_messages (
    id INT PRIMARY KEY AUTO_INCREMENT,
    session_id INT NOT NULL,
    sender ENUM('user', 'bot', 'system') NOT NULL,
    message_text TEXT NOT NULL,
    message_type ENUM('text', 'question', 'answer', 'validation', 'error', 'info', 'document_request', 'summary') DEFAULT 'text',
    field_id INT,
    is_validated BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE,
    FOREIGN KEY (field_id) REFERENCES form_fields(id),
    INDEX idx_messages_session (session_id),
    INDEX idx_messages_created (created_at)
) ENGINE=InnoDB;

-- Audit Logs Table
CREATE TABLE audit_logs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,
    admin_id INT,
    action VARCHAR(100) NOT NULL,
    entity_type VARCHAR(50),
    entity_id INT,
    old_value JSON,
    new_value JSON,
    ip_address VARCHAR(45),
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (admin_id) REFERENCES admins(id),
    INDEX idx_audit_user (user_id),
    INDEX idx_audit_action (action),
    INDEX idx_audit_created (created_at)
) ENGINE=InnoDB;

-- Payment Transactions Table
CREATE TABLE payment_transactions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    application_id INT NOT NULL,
    transaction_id VARCHAR(100) UNIQUE,
    amount DECIMAL(10,2) NOT NULL,
    currency VARCHAR(10) DEFAULT 'INR',
    status ENUM('pending', 'success', 'failed', 'refunded') DEFAULT 'pending',
    payment_gateway VARCHAR(50),
    gateway_response JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (application_id) REFERENCES applications(id),
    INDEX idx_payment_application (application_id),
    INDEX idx_payment_transaction (transaction_id)
) ENGINE=InnoDB;

-- Password Reset Tokens
CREATE TABLE password_reset_tokens (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    token VARCHAR(100) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    used_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_reset_user (user_id),
    INDEX idx_reset_token (token)
) ENGINE=InnoDB;
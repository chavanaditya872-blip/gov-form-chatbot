USE gov_form_chatbot;

-- Insert Default Admin
INSERT INTO admins (username, email, password_hash, full_name, role) 
VALUES ('admin', 'admin@govform.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYI5h2G2QIS', 'System Administrator', 'super_admin');

-- Insert Government Forms
INSERT INTO government_forms (form_code, form_name, department, category, description, official_website, fee_amount, requires_payment) VALUES
('PAN-001', 'PAN Card Application', 'Income Tax Department', 'Tax', 'Application for new Permanent Account Number (PAN) card', 'https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html', 107.00, TRUE),
('AADHAAR-001', 'Aadhaar Card Application', 'UIDAI', 'Identity', 'Apply for new Aadhaar card or update existing details', 'https://uidai.gov.in/', 0.00, FALSE),
('PASSPORT-001', 'Passport Application', 'Ministry of External Affairs', 'Travel', 'Apply for new passport or reissue', 'https://www.passportindia.gov.in/', 1500.00, TRUE),
('DL-001', 'Driving License Application', 'Transport Department', 'Transport', 'Apply for new driving license', 'https://parivahan.gov.in/', 500.00, TRUE),
('VOTER-001', 'Voter ID Application', 'Election Commission', 'Election', 'Apply for new voter ID card', 'https://voterportal.eci.gov.in/', 0.00, FALSE),
('INCOME-001', 'Income Certificate', 'Revenue Department', 'Certificate', 'Apply for income certificate', 'https://state.gov.in/', 50.00, TRUE),
('CASTE-001', 'Caste Certificate', 'Social Welfare Department', 'Certificate', 'Apply for caste certificate', 'https://state.gov.in/', 30.00, TRUE),
('DOMICILE-001', 'Domicile Certificate', 'Revenue Department', 'Certificate', 'Apply for domicile/residence certificate', 'https://state.gov.in/', 50.00, TRUE),
('BIRTH-001', 'Birth Certificate', 'Municipal Corporation', 'Certificate', 'Apply for birth certificate', 'https://crsorgi.gov.in/', 25.00, TRUE),
('DEATH-001', 'Death Certificate', 'Municipal Corporation', 'Certificate', 'Apply for death certificate', 'https://crsorgi.gov.in/', 25.00, TRUE),
('SCHOLARSHIP-001', 'Scholarship Application', 'Education Department', 'Education', 'Apply for government scholarship', 'https://scholarships.gov.in/', 0.00, FALSE),
('SCHEME-001', 'Government Scheme Application', 'Various Departments', 'Scheme', 'Apply for various government schemes', 'https://india.gov.in/', 0.00, FALSE);

-- Insert Form Fields for PAN Card
INSERT INTO form_fields (form_id, field_name, field_label, field_type, is_required, field_order, placeholder, help_text, example_value, validation_rules, field_group) VALUES
(1, 'full_name', 'Full Name', 'text', TRUE, 1, 'Enter your full name', 'Enter your name as it appears on your identity document. Do not use abbreviations.', 'Ashish Yenkure', '{"min_length": 3, "max_length": 100, "pattern": "^[a-zA-Z\\s]+$"}', 'Personal Details'),
(1, 'date_of_birth', 'Date of Birth', 'date', TRUE, 2, 'DD/MM/YYYY', 'Enter your date of birth exactly as shown on your official document.', '15/08/2000', '{"format": "DD/MM/YYYY", "min_age": 18}', 'Personal Details'),
(1, 'email', 'Email Address', 'email', TRUE, 3, 'Enter your email', 'We will send application updates to this email address.', 'ashish@example.com', '{"format": "email"}', 'Contact Details'),
(1, 'mobile_number', 'Mobile Number', 'phone', TRUE, 4, 'Enter 10-digit mobile number', 'Enter a valid 10-digit Indian mobile number for OTP verification.', '9876543210', '{"format": "indian_mobile", "length": 10}', 'Contact Details'),
(1, 'father_name', 'Father's Full Name', 'text', TRUE, 5, 'Enter father's full name', 'Enter your father's full name as per official records.', 'Ramesh Yenkure', '{"min_length": 3, "max_length": 100, "pattern": "^[a-zA-Z\\s]+$"}', 'Personal Details'),
(1, 'mother_name', 'Mother's Full Name', 'text', TRUE, 6, 'Enter mother's full name', 'Enter your mother's full name as per official records.', 'Sunita Yenkure', '{"min_length": 3, "max_length": 100, "pattern": "^[a-zA-Z\\s]+$"}', 'Personal Details'),
(1, 'address', 'Residential Address', 'textarea', TRUE, 7, 'Enter your complete address', 'Enter your current residential address with landmark for easy verification.', 'Flat 101, Sunrise Apartments, MG Road, Pune, Maharashtra', '{"min_length": 10, "max_length": 500}', 'Address Details'),
(1, 'city', 'City', 'text', TRUE, 8, 'Enter your city', 'Enter the city or town name.', 'Pune', '{"min_length": 2, "max_length": 50, "pattern": "^[a-zA-Z\\s]+$"}', 'Address Details'),
(1, 'state', 'State', 'select', TRUE, 9, 'Select your state', 'Select the state where you currently reside.', 'Maharashtra', '{"options": ["Andhra Pradesh", "Maharashtra", "Karnataka", "Tamil Nadu", "Uttar Pradesh", "Other"]}', 'Address Details'),
(1, 'pincode', 'PIN Code', 'pincode', TRUE, 10, 'Enter 6-digit PIN code', 'Enter the Postal Index Number (PIN) code of your area.', '411001', '{"format": "indian_pincode", "length": 6}', 'Address Details'),
(1, 'id_proof_type', 'Identity Proof Type', 'select', TRUE, 11, 'Select ID proof type', 'Select the document you will submit as identity proof.', 'Aadhaar Card', '{"options": ["Aadhaar Card", "Voter ID", "Passport", "Driving License", "Ration Card"]}', 'Documents'),
(1, 'id_proof_number', 'Identity Proof Number', 'text', TRUE, 12, 'Enter ID proof number', 'Enter the number of your selected identity document.', '1234 5678 9012', '{"min_length": 5, "max_length": 20}', 'Documents'),
(1, 'address_proof_type', 'Address Proof Type', 'select', TRUE, 13, 'Select address proof type', 'Select the document you will submit as address proof.', 'Aadhaar Card', '{"options": ["Aadhaar Card", "Voter ID", "Passport", "Electricity Bill", "Bank Statement"]}', 'Documents'),
(1, 'address_proof_number', 'Address Proof Number', 'text', TRUE, 14, 'Enter address proof number', 'Enter the number of your selected address proof document.', '1234 5678 9012', '{"min_length": 5, "max_length": 20}', 'Documents'),
(1, 'source_of_income', 'Source of Income', 'select', TRUE, 15, 'Select source of income', 'Select your primary source of income as per PAN guidelines.', 'Salary', '{"options": ["Salary", "Business", "Professional", "Capital Gains", "House Property", "Other"]}', 'Income Details');

-- Insert Required Documents for PAN Card
INSERT INTO required_documents (form_id, document_name, document_type, is_required, description) VALUES
(1, 'Identity Proof', 'id_proof', TRUE, 'Aadhaar card, Voter ID, Passport, or Driving License'),
(1, 'Address Proof', 'address_proof', TRUE, 'Aadhaar card, Voter ID, Passport, or utility bill'),
(1, 'Photograph', 'photograph', TRUE, 'Recent passport-size photograph with white background'),
(1, 'Signature', 'signature', TRUE, 'Clear signature on white paper'),
(1, 'Date of Birth Proof', 'dob_proof', TRUE, 'Birth certificate or 10th marksheet');
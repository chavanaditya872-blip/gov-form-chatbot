from flask import Flask, app, render_template, jsonify, request, session, redirect, url_for
from flask_cors import CORS
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import timedelta
from urllib.parse import quote_plus
import os
import re
import logging
from logging.handlers import RotatingFileHandler
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize extensions
db = SQLAlchemy()
login_manager = LoginManager()
jwt = JWTManager()
migrate = Migrate()

# User Model Definition
class User(db.Model, UserMixin):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100), default='')
    phone_number = db.Column(db.String(15), default='')
    language = db.Column(db.String(50), default='en')
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'full_name': self.full_name,
            'phone_number': self.phone_number,
            'language': self.language
        }


def create_directories():
    """Create all required directories using os.makedirs"""
    directories = [
        'static',
        'static/uploads',
        'static/generated_pdfs',
        'static/css',
        'static/js',
        'logs'
    ]
    
    for directory in directories:
        try:
            os.makedirs(directory, exist_ok=True)
            print(f"✅ Directory ready: {directory}")
        except Exception as e:
            print(f"⚠️ Could not create {directory}: {str(e)}")


def create_app():
    app = Flask(__name__)
    
    # Create required directories first
    create_directories()
    
    # Database Configuration
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = quote_plus(os.getenv('MYSQL_PASSWORD', 'ashi@20'))
    MYSQL_DB = os.getenv('MYSQL_DB', 'gov_form_chatbot')
    
    # Use MySQL connection
    app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}/{MYSQL_DB}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # App Configurations
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key')
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key')
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
    
    # Initialize extensions with app
    db.init_app(app)
    login_manager.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)
    CORS(app)
    
    # Login manager configuration
    login_manager.login_view = 'login_page'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))
    
    # Create tables automatically inside context
    with app.app_context():
        try:
            db.create_all()
            print("✅ Database tables created successfully")
        except Exception as e:
            print(f"⚠️ Could not create tables: {str(e)}")
    
    # ============ Page Routes ============
    @app.route('/')
    def index():
        return render_template('index.html')
    
    @app.route('/login')
    def login_page():
        return render_template('login.html')
    
    @app.route('/register')
    def register_page():
        return render_template('register.html')
    
    @app.route('/dashboard')
    @login_required
    def dashboard():
        return render_template('dashboard.html')
    
    @app.route('/form-select')
    @login_required
    def form_select():
        return render_template('form_select.html')
    
    @app.route('/health')
    def health():
        return jsonify({
            'status': 'ok',
            'message': 'GovForm Assistant is running'
        })

    @app.route('/chatbot/<int:form_id>')
    @login_required
    def chatbot_page(form_id):
        return render_template('chatbot.html', form_id=form_id)
    
    # ============ API Routes - Authentication ============
    @app.route('/api/auth/register', methods=['POST'])
    def api_register():
        """User registration endpoint"""
        try:
            data = request.get_json() or request.form
            
            email = data.get('email')
            password = data.get('password')
            username = data.get('username')
            full_name = data.get('full_name', '')
            phone_number = data.get('phone_number', '')
            language = data.get('preferred_language', data.get('language', 'en'))
            
            # Validate required fields
            if not email or not password:
                return jsonify({'error': 'Email and password are required'}), 400
            
            if not username:
                username = email.split('@')[0]
            
            # Validate email format
            email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(email_regex, email):
                return jsonify({'error': 'Invalid email format'}), 400
            
            # Validate password strength
            if len(password) < 8:
                return jsonify({'error': 'Password must be at least 8 characters'}), 400
            
            # Check if user already exists
            if User.query.filter_by(email=email).first():
                return jsonify({'error': 'User with this email already exists'}), 400
            
            # Create new user
            new_user = User(
                username=username,
                email=email,
                full_name=full_name,
                phone_number=phone_number,
                language=language
            )
            new_user.set_password(password)
            
            db.session.add(new_user)
            db.session.commit()
            
            # Create access token
            access_token = create_access_token(identity=str(new_user.id))
            
            app.logger.info(f"New user registered: {email}")
            print(f"✅ New user registered: {email}")
            
            return jsonify({
                'message': 'Registration successful',
                'access_token': access_token,
                'user': new_user.to_dict()
            }), 201
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Registration error: {str(e)}")
            print(f"❌ Registration error: {str(e)}")
            return jsonify({'error': f'Registration failed: {str(e)}'}), 500
    
    @app.route('/api/auth/login', methods=['POST'])
    def api_login():
        """User login endpoint"""
        try:
            data = request.get_json() or request.form
            
            email = data.get('email') or data.get('username')
            password = data.get('password')
            
            if not email or not password:
                return jsonify({'error': 'Email and password are required'}), 400
            
            # Find user by email or username
            user = User.query.filter(
                (User.email == email) | (User.username == email)
            ).first()
            
            if user and user.check_password(password):
                login_user(user)
                access_token = create_access_token(identity=str(user.id))
                
                print(f"✅ User logged in: {email}")
                
                return jsonify({
                    'message': 'Login successful',
                    'access_token': access_token,
                    'user': user.to_dict()
                }), 200
            
            return jsonify({'error': 'Invalid credentials'}), 401
            
        except Exception as e:
            print(f"❌ Login error: {str(e)}")
            return jsonify({'error': f'Login failed: {str(e)}'}), 500
    
    @app.route('/api/auth/logout', methods=['POST'])
    @jwt_required()
    def api_logout():
        """User logout endpoint"""
        try:
            logout_user()
            return jsonify({'message': 'Logout successful'}), 200
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/auth/profile', methods=['GET'])
    @jwt_required()
    def get_profile():
        """Get user profile"""
        try:
            user_id = get_jwt_identity()
            user = db.session.get(User, int(user_id))
            
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            return jsonify(user.to_dict()), 200
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/auth/profile', methods=['PUT'])
    @jwt_required()
    def update_profile():
        """Update user profile"""
        try:
            user_id = get_jwt_identity()
            user = db.session.get(User, int(user_id))
            
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            data = request.get_json()
            
            if 'full_name' in data:
                user.full_name = data['full_name']
            if 'phone_number' in data:
                user.phone_number = data['phone_number']
            if 'language' in data:
                user.language = data['language']
            
            db.session.commit()
            
            return jsonify({
                'message': 'Profile updated',
                'user': user.to_dict()
            }), 200
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/auth/applications', methods=['GET'])
    @jwt_required()
    def get_user_applications():
        """Get user applications"""
        return jsonify({'applications': []}), 200
    
    # ============ API Routes - Forms ============
    @app.route('/api/forms', methods=['GET'])
    def get_forms():
        """Get all available forms"""
        sample_forms = [
            {
                'id': 1,
                'form_code': 'PAN-001',
                'form_name': 'PAN Card Application',
                'department': 'Income Tax Department',
                'category': 'Tax',
                'description': 'Apply for new PAN card',
                'fee_amount': 107.00,
                'requires_payment': True,
                'processing_time': '7-10 days',
                'validity_period': 'Lifetime',
                'official_website': 'https://www.onlineservices.nsdl.com/'
            },
            {
                'id': 2,
                'form_code': 'AADHAAR-001',
                'form_name': 'Aadhaar Card Application',
                'department': 'UIDAI',
                'category': 'Identity',
                'description': 'Apply for new Aadhaar card',
                'fee_amount': 0,
                'requires_payment': False,
                'processing_time': '15-20 days',
                'validity_period': 'Lifetime',
                'official_website': 'https://uidai.gov.in/'
            },
            {
                'id': 3,
                'form_code': 'PASSPORT-001',
                'form_name': 'Passport Application',
                'department': 'Ministry of External Affairs',
                'category': 'Travel',
                'description': 'Apply for new passport',
                'fee_amount': 1500.00,
                'requires_payment': True,
                'processing_time': '30 days',
                'validity_period': '10 years',
                'official_website': 'https://www.passportindia.gov.in/'
            },
            {
                'id': 4,
                'form_code': 'DL-001',
                'form_name': 'Driving License',
                'department': 'Transport Department',
                'category': 'Transport',
                'description': 'Apply for new driving license',
                'fee_amount': 500.00,
                'requires_payment': True,
                'processing_time': '15 days',
                'validity_period': '20 years',
                'official_website': 'https://parivahan.gov.in/'
            },
            {
                'id': 5,
                'form_code': 'VOTER-001',
                'form_name': 'Voter ID Application',
                'department': 'Election Commission',
                'category': 'Election',
                'description': 'Apply for new voter ID',
                'fee_amount': 0,
                'requires_payment': False,
                'processing_time': '30 days',
                'validity_period': 'Lifetime',
                'official_website': 'https://voterportal.eci.gov.in/'
            },
            {
                'id': 6,
                'form_code': 'INCOME-001',
                'form_name': 'Income Certificate',
                'department': 'Revenue Department',
                'category': 'Certificate',
                'description': 'Apply for income certificate',
                'fee_amount': 50.00,
                'requires_payment': True,
                'processing_time': '7 days',
                'validity_period': '1 year',
                'official_website': 'https://state.gov.in/'
            }
        ]
        
        return jsonify({'forms': sample_forms}), 200
    
    @app.route('/api/forms/<int:form_id>', methods=['GET'])
    def get_form(form_id):
        """Get form details by ID"""
        forms = {
            1: {'id': 1, 'form_name': 'PAN Card Application', 'category': 'Tax'},
            2: {'id': 2, 'form_name': 'Aadhaar Card Application', 'category': 'Identity'},
            3: {'id': 3, 'form_name': 'Passport Application', 'category': 'Travel'},
            4: {'id': 4, 'form_name': 'Driving License', 'category': 'Transport'},
            5: {'id': 5, 'form_name': 'Voter ID Application', 'category': 'Election'},
            6: {'id': 6, 'form_name': 'Income Certificate', 'category': 'Certificate'}
        }
        
        form = forms.get(form_id)
        if not form:
            return jsonify({'error': 'Form not found'}), 404
        
        return jsonify(form), 200
    
    @app.route('/api/forms/categories', methods=['GET'])
    def get_categories():
        """Get form categories"""
        categories = ['Tax', 'Identity', 'Travel', 'Transport', 'Election', 'Certificate', 'Education', 'Scheme']
        return jsonify({'categories': categories}), 200
    
    return app


app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
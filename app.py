from flask_login import login_user
from flask_wtf.csrf import CSRFProtect
from flask import request
from sqlalchemy import or_, func
from dotenv import load_dotenv
from werkzeug.utils import secure_filename
import uuid
from flask import Flask, render_template, request, redirect, url_for, flash
import os
from werkzeug.utils import secure_filename
from flask_socketio import SocketIO, join_room, emit
from flask_mail import Mail, Message as MailMessage
import secrets
import hashlib
import time
from flask_migrate import Migrate
from flask import Flask, render_template, request, redirect, url_for, session
import os

from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    logout_user,
    login_required,
    current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
load_dotenv()

import cloudinary
import cloudinary.uploader

cloudinary.config(
    cloud_name=os.getenv('CLOUDINARY_CLOUD_NAME'),
    api_key=os.getenv('CLOUDINARY_API_KEY'),
    api_secret=os.getenv('CLOUDINARY_API_SECRET'),
    secure=True
)

# =====================================
# FLASK CONFIGURATION
# =====================================
app = Flask(
    __name__,
    instance_path=(
        "/tmp/instance"
        if os.environ.get("VERCEL")
        else os.path.join(os.path.dirname(os.path.abspath(__file__)), "instance")
    )
)
csrf = CSRFProtect()

@app.template_global()
def product_image_url(image):
    if not image:
        return ''

    if image.startswith(('http://', 'https://')):
        return image

    return url_for('static', filename='uploads/' + image)

socketio = SocketIO(
    app,
    async_mode='threading',
    cors_allowed_origins="*"
)

app.config['SECRET_KEY'] = os.getenv('CAMPUSKART_SECRET_KEY')
if not app.config['SECRET_KEY']:
    raise RuntimeError("CAMPUSKART_SECRET_KEY is missing from .env")
csrf.init_app(app)

PROFILE_UPLOAD_FOLDER = 'static/profile_uploads'

app.config['PROFILE_UPLOAD_FOLDER'] = PROFILE_UPLOAD_FOLDER

ALLOWED_PROFILE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

# Email Configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('CAMPUSKART_EMAIL')
app.config['MAIL_USERNAME'] = os.getenv('CAMPUSKART_EMAIL')
app.config['MAIL_PASSWORD'] = os.getenv('CAMPUSKART_EMAIL_APP_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('CAMPUSKART_EMAIL')
print("MAIL_USERNAME configured:", bool(app.config['MAIL_USERNAME']))

print("MAIL_DEFAULT_SENDER configured:", bool(app.config['MAIL_DEFAULT_SENDER']))

mail = Mail(app)

# Database Configuration
import os

database_url = os.environ.get('DATABASE_URL')

if database_url:
    if database_url.startswith('postgres://'):
        database_url = database_url.replace(
            'postgres://',
            'postgresql+psycopg2://',
            1
        )
    elif database_url.startswith('postgresql://'):
        database_url = database_url.replace(
            'postgresql://',
            'postgresql+psycopg2://',
            1
        )

    app.config['SQLALCHEMY_DATABASE_URI'] = database_url

else:
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///campuskart.db'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
migrate = Migrate(app, db)

# Login Configuration
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'


@app.before_request
def check_blocked_user():

    if current_user.is_authenticated and current_user.is_blocked:

        logout_user()

        flash(
            'Your account has been blocked by Admin. Please contact support.',
            'error'
        )

        return redirect(url_for('login'))

    
# Upload Configuration
app.config['UPLOAD_FOLDER'] = 'static/uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

products = []


# =====================================
# USER DATABASE MODEL
# =====================================

class User(UserMixin, db.Model):

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)

    college_name = db.Column(db.String(150), nullable=False, default='')

    email = db.Column(db.String(120), unique=True, nullable=False)

    password = db.Column(db.String(200), nullable=False)

    profile_image = db.Column(db.Text, nullable=True)

    is_admin = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    is_super_admin = db.Column(
    db.Boolean,
    default=False,
    nullable=False
)

    is_blocked = db.Column(
    db.Boolean,
    default=False,
    nullable=False
)

    phone_number = db.Column(db.String(15), unique=True, nullable=True)

    roll_number = db.Column(db.String(50), unique=True, nullable=True)

    semester = db.Column(db.String(20), nullable=True)

    email_verified = db.Column(db.Boolean, default=False)

    phone_verified = db.Column(db.Boolean, default=False)

    email_otp_hash = db.Column(db.String(64), nullable=True)

    email_otp_expiry = db.Column(db.Float, nullable=True)

    # Change Email Verification Fields

    pending_email = db.Column(
        db.String(120),
        nullable=True
    )

    change_email_otp_hash = db.Column(
        db.String(64),
        nullable=True
    )

    change_email_otp_expiry = db.Column(
        db.Float,
        nullable=True
    )

    # Notification Preferences
    notify_messages = db.Column(db.Boolean, default=True, nullable=False)
    notify_product_updates = db.Column(db.Boolean, default=True, nullable=False)
    notify_favourites = db.Column(db.Boolean, default=True, nullable=False)

    # Privacy Settings
    profile_public = db.Column(db.Boolean, default=True, nullable=False)

# =====================================
# PRODUCT DATABASE MODEL
# =====================================

class Product(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(150), nullable=False)

    price = db.Column(db.Float, nullable=False)

    category = db.Column(db.String(100), nullable=False)

    description = db.Column(db.Text, nullable=False)

    image = db.Column(db.String(200), nullable=True)

    seller_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    seller = db.relationship('User', backref='products')
    is_sold = db.Column(db.Boolean, default=False, nullable=False)
    is_deleted = db.Column(db.Boolean, default=False, nullable=False)

class ProductImage(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    product_id = db.Column(
        db.Integer,
        db.ForeignKey('product.id'),
        nullable=False
    )

    image_name = db.Column(
    db.Text,
    nullable=False
)

    product = db.relationship(
        'Product',
        backref=db.backref(
            'images',
            lazy=True,
            cascade='all, delete-orphan'
        )
    )

class Favourite(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    product_id = db.Column(
        db.Integer,
        db.ForeignKey('product.id'),
        nullable=False
    )

    user = db.relationship('User', backref='favourites')
    product = db.relationship('Product')
    
    __table_args__ = (
        db.UniqueConstraint(
            'user_id',
            'product_id',
            name='unique_user_favourite'
        ),
    )

class RecentlyViewed(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    product_id = db.Column(
        db.Integer,
        db.ForeignKey('product.id'),
        nullable=False
    )

    viewed_at = db.Column(
        db.DateTime,
        server_default=db.func.now()
    )

    user = db.relationship('User')
    product = db.relationship('Product')

    __table_args__ = (
        db.UniqueConstraint(
            'user_id',
            'product_id',
            name='unique_user_recently_viewed'
        ),
    )

class ProductView(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    product_id = db.Column(
        db.Integer,
        db.ForeignKey('product.id'),
        nullable=False
    )

    viewer_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=True
    )

    viewed_at = db.Column(
        db.DateTime,
        server_default=db.func.now()
    )

    product = db.relationship('Product')
    viewer = db.relationship('User')

class Notification(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)

    is_read = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.now()
    )

    user = db.relationship('User')


class ContactMessage(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    subject = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)

    is_read = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.now()
    )

    user = db.relationship('User')

class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    reporter_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    reported_user_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=True
    )

    product_id = db.Column(
        db.Integer,
        db.ForeignKey('product.id'),
        nullable=True
    )

    reason = db.Column(
        db.String(150),
        nullable=False
    )

    details = db.Column(
        db.Text,
        nullable=True
    )

    status = db.Column(
        db.String(30),
        default='Pending',
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.now()
    )

    reporter = db.relationship(
        'User',
        foreign_keys=[reporter_id]
    )

    reported_user = db.relationship(
        'User',
        foreign_keys=[reported_user_id]
    )

    product = db.relationship('Product')

class BlockedUser(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    blocker_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    blocked_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.now()
    )

    blocker = db.relationship(
        'User',
        foreign_keys=[blocker_id]
    )

    blocked = db.relationship(
        'User',
        foreign_keys=[blocked_id]
    )

    __table_args__ = (
        db.UniqueConstraint(
            'blocker_id',
            'blocked_id',
            name='unique_blocked_user'
        ),
    )

class MarketplaceTransaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    product_id = db.Column(
        db.Integer,
        db.ForeignKey('product.id'),
        nullable=False
    )

    buyer_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    seller_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    status = db.Column(
        db.String(30),
        default='Pending',
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.now()
    )

    completed_at = db.Column(
        db.DateTime,
        nullable=True
    )

    product = db.relationship('Product')

    buyer = db.relationship(
        'User',
        foreign_keys=[buyer_id]
    )

    seller = db.relationship(
        'User',
        foreign_keys=[seller_id]
    )

# =====================================
# CHAT DATABASE MODELS
# =====================================

class Conversation(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    buyer_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    seller_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    product_id = db.Column(
        db.Integer,
        db.ForeignKey('product.id'),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.now()
    )

    product = db.relationship(
        'Product',
        backref='conversations'
    )

    buyer = db.relationship(
        'User',
        foreign_keys=[buyer_id]
    )

    seller = db.relationship(
        'User',
        foreign_keys=[seller_id]
    )


class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    conversation_id = db.Column(
        db.Integer,
        db.ForeignKey('conversation.id'),
        nullable=False
    )

    sender_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    content = db.Column(
        db.Text,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.now()
    )

# =====================================
# LOAD LOGGED-IN USER
# =====================================

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# =====================================
# REGISTER ROUTE
# =====================================

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        # Get form data
        name = request.form.get('name', '').strip()
        college_name = request.form.get('college_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone_number = request.form.get('phone_number', '').strip()
        roll_number = request.form.get('roll_number', '').strip()
        semester = request.form.get('semester', '').strip()
        password = request.form.get('password', '')

        # Required field validation
        if not name:
            return "Please enter your name!"

        if not college_name:
            return "College name is required!"

        if not email:
            return "Please enter your email!"

        if not phone_number:
            return "Please enter your phone number!"

        if not roll_number:
            return "Please enter your roll number!"

        if not password:
            return "Please enter your password!"

        # Check existing email
        existing_user = User.query.filter_by(email=email).first()

        if existing_user and existing_user.email_verified:
            return "Email already registered!"

        # Reuse unverified account or create new account
        if existing_user:
            user = existing_user
        else:
            user = User(email=email)

        # Check duplicate phone number
        phone_user = User.query.filter(
            User.phone_number == phone_number,
            User.id != user.id if user.id else True
        ).first()

        if phone_user:
            return "Phone number already registered!"

        # Check duplicate roll number
        roll_user = User.query.filter(
            User.roll_number == roll_number,
            User.id != user.id if user.id else True
        ).first()

        if roll_user:
            return "Roll number already registered!"

        # Generate 6-digit OTP
        otp = str(secrets.randbelow(900000) + 100000)

        # Save user details
        user.name = name
        user.college_name = college_name
        user.email = email
        user.phone_number = phone_number
        user.roll_number = roll_number
        user.semester = semester
        user.password = generate_password_hash(password)

        # Email verification status
        user.email_verified = False
        user.phone_verified = False

        # Save OTP hash
        user.email_otp_hash = hashlib.sha256(
            (otp + app.config['SECRET_KEY']).encode()
        ).hexdigest()

        # OTP expiry: 5 minutes
        user.email_otp_expiry = time.time() + 300

        # Save user
        db.session.add(user)
        db.session.commit()

        # Send verification email
        try:

            msg = MailMessage(
                subject="CampusKart - Email Verification OTP",
                recipients=[email],
                body=f"""
Hello {name},

Your CampusKart email verification OTP is:

{otp}

This OTP is valid for 5 minutes.

Do not share this OTP with anyone.

CampusKart Team
"""
            )

            mail.send(msg)

            session['pending_email'] = email

            return redirect(url_for('verify_email'))

        except Exception as e:

          print("EMAIL ERROR:", repr(e))

          return "Email sending failed! Please check terminal."

    return render_template('register.html')



# =====================================
# VERIFY EMAIL ROUTE
# =====================================

@app.route('/verify-email', methods=['GET', 'POST'])
def verify_email():

    email = session.get('pending_email')

    if not email:
        return redirect(url_for('register'))

    user = User.query.filter_by(email=email).first()

    if not user:
        return redirect(url_for('register'))

    if user.email_verified:
        session.pop('pending_email', None)
        login_user(user)
        return redirect(url_for('home'))

    if request.method == 'POST':

        otp = request.form.get('otp', '').strip()

        entered_hash = hashlib.sha256(
            (otp + app.config['SECRET_KEY']).encode()
        ).hexdigest()

        if not user.email_otp_expiry or time.time() > user.email_otp_expiry:
            return "OTP expired! Please request a new OTP."

        if entered_hash != user.email_otp_hash:
            return "Invalid OTP! Please try again."

        user.email_verified = True
        user.email_otp_hash = None
        user.email_otp_expiry = None

        db.session.commit()

        session.pop('pending_email', None)

        login_user(user)

        return redirect(url_for('home'))

    return render_template('verify_email.html')
# =====================================
# RESEND OTP ROUTE
# =====================================

@app.route('/resend-otp', methods=['POST'])
def resend_otp():

    email = session.get('pending_email')

    if not email:
        return redirect(url_for('register'))

    user = User.query.filter_by(email=email).first()

    if not user or user.email_verified:
        return redirect(url_for('login'))

    # Generate new OTP
    otp = str(secrets.randbelow(900000) + 100000)

    otp_hash = hashlib.sha256(
        (otp + app.config['SECRET_KEY']).encode()
    ).hexdigest()

    try:

        msg = MailMessage(
            subject="CampusKart - New Verification OTP",
            recipients=[email],
            body=f"""
Hello {user.name},

Your new CampusKart verification OTP is:

{otp}

This OTP is valid for 5 minutes.

Do not share this OTP with anyone.

CampusKart Team
"""
        )

        mail.send(msg)

        user.email_otp_hash = otp_hash
        user.email_otp_expiry = time.time() + 300

        db.session.commit()

        return redirect(url_for('verify_email'))

    except Exception:

        db.session.rollback()

        return "Email sending failed! Please try again later."


# =====================================
# LOGIN ROUTE
# =====================================

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not email:
            return "Please enter your email!"

        if not password:
            return "Please enter your password!"

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):

            # Blocked User Protection
            if user.is_blocked:
                return "Your account has been blocked by Admin. Please contact support."

            # Email Verification
            if not user.email_verified:
                return "Please verify your email before login!"

            login_user(user)

            return redirect(url_for('home'))

        return "Invalid Email or Password!"

    return render_template('login.html')

# =====================================
# FORGOT PASSWORD ROUTE
# =====================================

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():

    if request.method == 'POST':

        email = request.form.get('email', '').strip().lower()

        user = User.query.filter_by(email=email).first()

        if not user or not user.email_verified:
            return "If this verified email is registered, an OTP can be sent."

        otp = str(secrets.randbelow(900000) + 100000)

        user.email_otp_hash = hashlib.sha256(
            (otp + app.config['SECRET_KEY']).encode()
        ).hexdigest()

        user.email_otp_expiry = time.time() + 300

        try:
            msg = Message(
                subject="CampusKart - Password Reset OTP",
                recipients=[email],
                body=f"""
Hello {user.name},

Your password reset OTP is:

{otp}

This OTP is valid for 5 minutes.

Do not share this OTP with anyone.

CampusKart Team
"""
            )

            mail.send(msg)
            db.session.commit()

            session['pending_reset_email'] = email

            return redirect(url_for('reset_password'))

        except Exception:
            db.session.rollback()
            return "Email sending failed! Please try again."

    return render_template('forgot_password.html')


# =====================================
# RESET PASSWORD ROUTE
# =====================================

@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():

    email = session.get('pending_reset_email')

    if not email:
        return redirect(url_for('forgot_password'))

    user = User.query.filter_by(email=email).first()

    if not user:
        session.pop('pending_reset_email', None)
        return redirect(url_for('forgot_password'))

    if request.method == 'POST':

        otp = request.form.get('otp', '').strip()
        new_password = request.form.get('password', '')

        entered_hash = hashlib.sha256(
            (otp + app.config['SECRET_KEY']).encode()
        ).hexdigest()

        if not user.email_otp_expiry or time.time() > user.email_otp_expiry:
            return "OTP expired! Please request a new OTP."

        if entered_hash != user.email_otp_hash:
            return "Invalid OTP! Please try again."

        if len(new_password) < 8:
            return "Password must be at least 8 characters."

        user.password = generate_password_hash(new_password)
        user.email_otp_hash = None
        user.email_otp_expiry = None

        db.session.commit()

        session.pop('pending_reset_email', None)

        return redirect(url_for('login'))

    return render_template('reset_password.html')


# =====================================
# LOGOUT ROUTE
# =====================================

@app.route('/logout')
def logout():

    logout_user()

    return redirect(url_for('login'))



# =====================================
# HOME ROUTE - COLLEGE WISE PRODUCTS
# =====================================

@app.route('/')
@login_required
def home():

    products = Product.query.join(
        User,
        Product.seller_id == User.id
    ).filter(
        Product.is_sold == False,
        Product.is_deleted == False,
        func.lower(func.trim(User.college_name)) ==
        func.lower(func.trim(current_user.college_name))
    ).order_by(
        Product.id.desc()
    ).all()

    return render_template(
        'index.html',
        products=products
    )


@app.route('/search')
@login_required
def search():

    query = request.args.get('q', '').strip()

    products = []

    if query:
        products = Product.query.join(
            User,
            Product.seller_id == User.id
        ).filter(
            User.college_name == current_user.college_name,
            Product.is_sold == False,
            Product.is_deleted == False,
            db.or_(
                Product.title.ilike(f'%{query}%'),
                Product.description.ilike(f'%{query}%'),
                Product.category.ilike(f'%{query}%')
            )
        ).order_by(
            Product.id.desc()
        ).all()

    return render_template(
        'search_results.html',
        products=products,
        query=query
    )

# =====================================
# SELL PRODUCT ROUTE
# =====================================

@app.route('/sell', methods=['GET', 'POST'])
@login_required
def sell():

    if request.method == 'POST':

        title = request.form.get('title', '').strip()
        price = request.form.get('price', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()

        images = request.files.getlist('images')

        images = [
            image for image in images
            if image and image.filename
        ]

        if len(images) == 0:
            return "Please upload at least one image!"

        if len(images) > 5:
            return "Maximum 5 images are allowed!"

        for image in images:
            if not image.mimetype.startswith('image/'):
                return "Please upload only image files!"

        # Validate price separately
        try:
            product_price = float(price)

            if product_price <= 0:
                return "Price must be greater than zero!"

        except (ValueError, TypeError):
            return "Please enter a valid product price!"

        # Upload and save product
        try:

            saved_images = []

            for image in images:

                result = cloudinary.uploader.upload(
                    image,
                    folder="campuskart/products",
                    resource_type="image"
                )

                image_url = result.get("secure_url")

                if not image_url:
                    raise Exception("Cloudinary upload failed")

                saved_images.append(image_url)

            product = Product(
                title=title,
                price=product_price,
                category=category,
                description=description,
                image=saved_images[0],
                seller_id=current_user.id
            )

            db.session.add(product)
            db.session.flush()

            for image_url in saved_images:

                product_image = ProductImage(
                    product_id=product.id,
                    image_name=image_url
                )

                db.session.add(product_image)

            db.session.commit()

            return redirect(url_for('home'))

        except Exception:
            db.session.rollback()
            app.logger.exception("Product upload failed")
            return "Product upload failed. Please check the server logs.", 500

    return render_template('sell.html')


# =====================================
# PRODUCT DETAILS - COLLEGE SECURITY
# =====================================

@app.route('/product/<int:product_id>')
@login_required
def product_details(product_id):

    product = db.session.get(Product, product_id)

    if not product:
        return "Product not found", 404

    # College Security (Case-insensitive)
    seller_college = (product.seller.college_name or '').strip().lower()
    current_college = (current_user.college_name or '').strip().lower()

    if seller_college != current_college:
        return "Access denied! This product belongs to another college.", 403

    if product.is_deleted:
        return "This product is no longer available.", 404

    if product.is_sold and product.seller_id != current_user.id:
        return "This product has already been sold.", 404

    # Check Favourite
    is_favourite = Favourite.query.filter_by(
        user_id=current_user.id,
        product_id=product_id
    ).first() is not None

    # Recently Viewed
    recent = RecentlyViewed.query.filter_by(
        user_id=current_user.id,
        product_id=product_id
    ).first()

    if recent:
        recent.viewed_at = db.func.now()

    else:
        recent = RecentlyViewed(
            user_id=current_user.id,
            product_id=product_id
        )
        db.session.add(recent)

    db.session.commit()

    return render_template(
        'product_details.html',
        product=product,
        is_favourite=is_favourite
    )

@app.route('/toggle-favourite/<int:product_id>', methods=['POST'])
@login_required
def toggle_favourite(product_id):

    product = db.session.get(Product, product_id)

    if not product:
        return "Product not found", 404

    favourite = Favourite.query.filter_by(
        user_id=current_user.id,
        product_id=product_id
    ).first()

    if favourite:
        db.session.delete(favourite)
        db.session.commit()
        flash("Removed from favourites.", "success")
    else:
        new_favourite = Favourite(
            user_id=current_user.id,
            product_id=product_id
        )
        db.session.add(new_favourite)
        db.session.commit()
        flash("Added to favourites!", "success")

    return redirect(request.referrer or url_for('home'))


# =====================================
# START CHAT - COLLEGE SECURITY
# =====================================

@app.route('/start-chat/<int:product_id>')
@login_required
def start_chat(product_id):

    product = db.session.get(Product, product_id)

    if not product:
        return "Product not found", 404

    # College Security (Case-insensitive)
    seller_college = (product.seller.college_name or '').strip().lower()
    current_college = (current_user.college_name or '').strip().lower()

    if seller_college != current_college:
        return "Access denied! You can only chat with students from your college.", 403

    if product.is_sold or product.is_deleted:
        return "This product is no longer available.", 403

    if product.seller_id == current_user.id:
        return "You cannot chat with yourself!", 403

    conversation = Conversation.query.filter_by(
        buyer_id=current_user.id,
        seller_id=product.seller_id,
        product_id=product.id
    ).first()

    if not conversation:

        conversation = Conversation(
            buyer_id=current_user.id,
            seller_id=product.seller_id,
            product_id=product.id
        )

        db.session.add(conversation)
        db.session.commit()

    return redirect(
        url_for('chat', conversation_id=conversation.id)
    )

# =====================================
# MY FAVOURITES - COLLEGE WISE
# =====================================

@app.route('/my-favourites')
@login_required
def my_favourites():

    favourites = Favourite.query.join(
        Product,
        Favourite.product_id == Product.id
    ).join(
        User,
        Product.seller_id == User.id
    ).filter(
        Favourite.user_id == current_user.id,
        User.college_name == current_user.college_name,
        Product.is_sold == False,
        Product.is_deleted == False
    ).all()

    return render_template(
        'my_favourites.html',
        favourites=favourites
    )


@app.route('/my-listings')
@login_required
def my_listings():
    products = Product.query.filter_by(
        seller_id=current_user.id
    ).order_by(Product.id.desc()).all()

    return render_template(
        'my_listings.html',
        products=products
    )

# =====================================
# RECENTLY VIEWED - COLLEGE WISE
# =====================================

@app.route('/recently-viewed')
@login_required
def recently_viewed():

    recent_products = RecentlyViewed.query.join(
        Product,
        RecentlyViewed.product_id == Product.id
    ).join(
        User,
        Product.seller_id == User.id
    ).filter(
        RecentlyViewed.user_id == current_user.id,
        User.college_name == current_user.college_name,
        Product.is_sold == False,
        Product.is_deleted == False
    ).order_by(
        RecentlyViewed.viewed_at.desc()
    ).all()

    return render_template(
        'recently_viewed.html',
        recent_products=recent_products
    )


@app.route('/profile')
@login_required
def profile():

    return render_template(
        'profile.html',
        user=current_user
    )



ALLOWED_PROFILE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}


def allowed_profile_file(filename):
    return (
        '.' in filename
        and filename.rsplit('.', 1)[1].lower() in ALLOWED_PROFILE_EXTENSIONS
    )

@app.route('/user-profile/<int:user_id>')
@login_required
def public_profile(user_id):

    user = db.session.get(User, user_id)

    if not user:
        return "User not found", 404

    # Same college security
    if user.college_name != current_user.college_name:
        return "Access denied!", 403

    products = Product.query.filter_by(
        seller_id=user.id,
        is_sold=False,
        is_deleted=False
    ).order_by(Product.id.desc()).all()

    return render_template(
        'public_profile.html',
        user=user,
        products=products
    )


@app.route('/seller/<int:user_id>')
@login_required
def public_seller_profile(user_id):

    seller = db.session.get(User, user_id)

    if not seller:
        return "Seller not found", 404

    if not seller.profile_public:
        return "This seller's profile is private.", 403

    # College Security (case-insensitive + extra spaces ignored)
    seller_college = (seller.college_name or '').strip().lower()
    current_college = (current_user.college_name or '').strip().lower()

    if seller_college != current_college:
        return "Access denied! This seller belongs to another college.", 403

    products = Product.query.filter_by(
        seller_id=seller.id,
        is_sold=False,
        is_deleted=False
    ).order_by(
        Product.id.desc()
    ).all()

    return render_template(
        'seller_profile.html',
        seller=seller,
        products=products
    )

@app.route('/account-settings')
@login_required
def account_settings():
    return render_template('account_settings.html')


@app.route('/help-support')
@login_required
def help_support():
    return render_template('help_support.html')


@app.route('/contact-us', methods=['GET', 'POST'])
@login_required
def contact_us():

    if request.method == 'POST':

        subject = request.form.get('subject', '').strip()
        message = request.form.get('message', '').strip()

        if not subject or not message:
            flash('Please fill in all fields.', 'error')
            return redirect(url_for('contact_us'))

        if len(subject) > 150 or len(message) > 2000:
            flash('Subject or message is too long.', 'error')
            return redirect(url_for('contact_us'))

        contact = ContactMessage(
            user_id=current_user.id,
            name=current_user.name,
            email=current_user.email,
            subject=subject,
            message=message
        )

        try:
            db.session.add(contact)
            db.session.commit()
            flash('Thank you! Your message has been submitted successfully.', 'success')

        except Exception:
            db.session.rollback()
            flash('Something went wrong. Please try again.', 'error')

        return redirect(url_for('contact_us'))

    return render_template('contact_us.html')

@app.route('/admin')
@login_required
def admin_dashboard():

    if not current_user.is_admin:
        flash('Access denied! Admin only.', 'error')
        return redirect(url_for('home'))

    # USER STATISTICS
    total_users = User.query.count()

    total_admins = User.query.filter_by(
        is_admin=True
    ).count()

    blocked_users = User.query.filter_by(
        is_blocked=True
    ).count()

    # PRODUCT STATISTICS
    total_products = Product.query.count()

    available_products = Product.query.filter_by(
        is_sold=False,
        is_deleted=False
    ).count()

    sold_products = Product.query.filter_by(
        is_sold=True,
        is_deleted=False
    ).count()

    deleted_products = Product.query.filter_by(
        is_deleted=True
    ).count()

    # REPORT STATISTICS
    total_reports = Report.query.count()

    pending_reports = Report.query.filter_by(
        status='Pending'
    ).count()

    resolved_reports = Report.query.filter_by(
        status='Resolved'
    ).count()

    # CONTACT MESSAGE STATISTICS
    total_messages = ContactMessage.query.count()

    unread_messages = ContactMessage.query.filter_by(
        is_read=False
    ).count()

    return render_template(
        'admin_dashboard.html',
        total_users=total_users,
        total_admins=total_admins,
        blocked_users=blocked_users,
        total_products=total_products,
        available_products=available_products,
        sold_products=sold_products,
        deleted_products=deleted_products,
        total_reports=total_reports,
        pending_reports=pending_reports,
        resolved_reports=resolved_reports,
        total_messages=total_messages,
        unread_messages=unread_messages
    )


@app.route('/admin/messages')
@login_required
def admin_messages():

    if not current_user.is_admin:
        flash('Access denied! Admin only.', 'error')
        return redirect(url_for('home'))

    messages = ContactMessage.query.order_by(
        ContactMessage.created_at.desc()
    ).all()

    return render_template(
        'admin_messages.html',
        messages=messages
    )

@app.route('/admin/users')
@login_required
def admin_users():

    if not current_user.is_admin:
        flash('Access denied! Admin only.', 'error')
        return redirect(url_for('home'))

    users = User.query.order_by(User.id.desc()).all()

    return render_template(
        'admin_users.html',
        users=users
    )

@app.route('/admin/admins')
@login_required
def manage_admins():

    

    if not (current_user.is_admin and current_user.is_super_admin):
        flash('Access denied! Super Admin only.', 'error')
        return redirect(url_for('home'))

    admins = User.query.filter_by(
        is_admin=True
    ).order_by(User.id.desc()).all()

    users = User.query.filter_by(
        is_admin=False
    ).order_by(User.id.desc()).all()

    return render_template(
        'manage_admins.html',
        admins=admins,
        users=users
    )
    

@app.route('/admin/admins/<int:user_id>/<action>', methods=['POST'])
@login_required
def manage_admin_role(user_id, action):

    # Super Admin security check
    if not (current_user.is_admin and current_user.is_super_admin):
        flash('Access denied! Super Admin only.', 'error')
        return redirect(url_for('home'))

    user = User.query.get_or_404(user_id)

    # Super Admin protection
    if user.is_super_admin:
        flash('Main Super Admin role cannot be changed!', 'error')
        return redirect(url_for('manage_admins'))

    if action == 'promote':

        if user.is_admin:
            flash('This user is already an Admin.', 'error')
        else:
            user.is_admin = True
            db.session.commit()
            flash('User promoted to Admin successfully!', 'success')

    elif action == 'demote':

        if not user.is_admin:
            flash('This user is not an Admin.', 'error')
        else:
            user.is_admin = False
            db.session.commit()
            flash('Admin demoted to normal user successfully!', 'success')

    else:
        flash('Invalid action!', 'error')

    return redirect(url_for('manage_admins'))


@app.route('/admin/products')
@login_required
def admin_products():

    if not current_user.is_admin:
        flash('Access denied! Admin only.', 'error')
        return redirect(url_for('home'))

    # Search and filter values
    search = request.args.get('search', '').strip()
    category = request.args.get('category', '').strip()
    status = request.args.get('status', '').strip()
    listing = request.args.get('listing', '').strip()
    sort = request.args.get('sort', 'latest')

    # Base query
    query = Product.query.join(User)

    # Search by ID, product name or seller name
    if search:
        search_filter = [
            Product.title.ilike(f'%{search}%'),
            User.name.ilike(f'%{search}%')
        ]

        if search.isdigit():
            search_filter.append(Product.id == int(search))

        query = query.filter(or_(*search_filter))

    # Category filter
    if category:
        query = query.filter(Product.category == category)

    # Available / Sold filter
    if status == 'available':
        query = query.filter(
            Product.is_sold == False,
            Product.is_deleted == False
        )

    elif status == 'sold':
        query = query.filter(
            Product.is_sold == True,
            Product.is_deleted == False
        )

    # Active / Deleted filter
    if listing == 'active':
        query = query.filter(Product.is_deleted == False)

    elif listing == 'deleted':
        query = query.filter(Product.is_deleted == True)

    # Sorting
    if sort == 'oldest':
        query = query.order_by(Product.id.asc())

    elif sort == 'price_low':
        query = query.order_by(Product.price.asc())

    elif sort == 'price_high':
        query = query.order_by(Product.price.desc())

    else:
        query = query.order_by(Product.id.desc())

    products = query.all()

    # Available categories
    categories = [
        item[0] for item in
        db.session.query(Product.category).distinct().all()
    ]

    return render_template(
        'admin_products.html',
        products=products,
        categories=categories,
        search=search,
        selected_category=category,
        selected_status=status,
        selected_listing=listing,
        selected_sort=sort
    )

@app.route('/admin/reports')
@login_required
def admin_reports():

    if not current_user.is_admin:
        flash('Access denied! Admin only.', 'error')
        return redirect(url_for('home'))

    reports = Report.query.order_by(
        Report.created_at.desc()
    ).all()

    total_reports = Report.query.count()

    pending_reports = Report.query.filter_by(
        status='Pending'
    ).count()

    resolved_reports = Report.query.filter_by(
        status='Resolved'
    ).count()

    dismissed_reports = Report.query.filter_by(
        status='Dismissed'
    ).count()

    return render_template(
        'admin_reports.html',
        reports=reports,
        total_reports=total_reports,
        pending_reports=pending_reports,
        resolved_reports=resolved_reports,
        dismissed_reports=dismissed_reports
    )

@app.route('/admin/reports/<int:report_id>/status/<string:status>', methods=['POST'])
@login_required
def admin_update_report_status(report_id, status):

    if not current_user.is_admin:
        flash('Access denied! Admin only.', 'error')
        return redirect(url_for('home'))

    if status not in ['Resolved', 'Dismissed']:
        flash('Invalid report status!', 'error')
        return redirect(url_for('admin_reports'))

    report = db.session.get(Report, report_id)

    if not report:
        flash('Report not found!', 'error')
        return redirect(url_for('admin_reports'))

    report.status = status

    db.session.commit()

    flash(f'Report marked as {status}!', 'success')

    return redirect(url_for('admin_reports'))


@app.route('/admin/reports/<int:report_id>/delete', methods=['POST'])
@login_required
def admin_delete_report(report_id):

    if not current_user.is_admin:
        flash('Access denied! Admin only.', 'error')
        return redirect(url_for('home'))

    report = db.session.get(Report, report_id)

    if not report:
        flash('Report not found!', 'error')
        return redirect(url_for('admin_reports'))

    db.session.delete(report)
    db.session.commit()

    flash('Report deleted successfully!', 'success')

    return redirect(url_for('admin_reports'))

@app.route('/admin/users/<int:user_id>/toggle-block', methods=['POST'])
@login_required
def admin_toggle_user_block(user_id):

    # Admin authorization
    if not current_user.is_admin:
        flash('Access denied! Admin only.', 'error')
        return redirect(url_for('home'))

    user = User.query.get_or_404(user_id)

    # Prevent self-blocking
    if user.id == current_user.id:
        flash('You cannot block your own account!', 'error')
        return redirect(url_for('admin_users'))

    # Protect all admin accounts
    if user.is_admin or user.is_super_admin:
        flash('You cannot block an admin account!', 'error')
        return redirect(url_for('admin_users'))

    user.is_blocked = not user.is_blocked

    db.session.commit()

    if user.is_blocked:
        flash('User blocked successfully!', 'success')
    else:
        flash('User unblocked successfully!', 'success')

    return redirect(url_for('admin_users'))

@app.route('/admin/products/<int:product_id>/toggle-sold', methods=['POST'])
@login_required
def admin_toggle_product_sold(product_id):

    if not current_user.is_admin:
        flash('Access denied! Admin only.', 'error')
        return redirect(url_for('home'))

    product = db.session.get(Product, product_id)

    if not product:
        flash('Product not found!', 'error')
        return redirect(url_for('admin_products'))

    if product.is_deleted:
        flash('Restore the product before changing its sold status!', 'error')
        return redirect(url_for('admin_products'))

    product.is_sold = not product.is_sold

    db.session.commit()

    if product.is_sold:
        flash('Product marked as Sold!', 'success')
    else:
        flash('Product marked as Available!', 'success')

    return redirect(url_for('admin_products'))



@app.route('/admin/messages/<int:message_id>/toggle-read', methods=['POST'])
@login_required
def admin_toggle_message_read(message_id):

    if not current_user.is_admin:
        flash('Access denied! Admin only.', 'error')
        return redirect(url_for('home'))

    msg = ContactMessage.query.get_or_404(message_id)

    msg.is_read = not msg.is_read

    db.session.commit()

    flash('Message status updated successfully!', 'success')

    return redirect(url_for('admin_messages'))


@app.route('/admin/messages/<int:message_id>/delete', methods=['POST'])
@login_required
def admin_delete_message(message_id):

    if not current_user.is_admin:
        flash('Access denied! Admin only.', 'error')
        return redirect(url_for('home'))

    msg = ContactMessage.query.get_or_404(message_id)

    try:
        db.session.delete(msg)
        db.session.commit()

        flash('Message deleted successfully!', 'success')

    except Exception:
        db.session.rollback()
        flash('Unable to delete message.', 'error')

    return redirect(url_for('admin_messages'))


@app.route('/privacy-policy')
@login_required
def privacy_policy():
    return render_template('privacy_policy.html')


@app.route('/terms-conditions')
@login_required
def terms_conditions():
    return render_template('terms_conditions.html')


@app.route('/about')
@login_required
def about():
    return render_template('about.html')

@app.route('/notifications')
@login_required
def notifications():

    notifications_list = Notification.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Notification.created_at.desc()
    ).all()

    unread_count = Notification.query.filter_by(
        user_id=current_user.id,
        is_read=False
    ).count()

    return render_template(
        'notifications.html',
        notifications=notifications_list,
        unread_count=unread_count
    )


@app.route('/mark-notification-read/<int:notification_id>', methods=['POST'])
@login_required
def mark_notification_read(notification_id):

    notification = db.session.get(Notification, notification_id)

    if not notification:
        flash('Notification not found!', 'error')
        return redirect(url_for('notifications'))

    if notification.user_id != current_user.id:
        return "Access denied!", 403

    notification.is_read = True
    db.session.commit()

    return redirect(url_for('notifications'))


@app.route('/mark-all-notifications-read', methods=['POST'])
@login_required
def mark_all_notifications_read():

    Notification.query.filter_by(
        user_id=current_user.id,
        is_read=False
    ).update(
        {'is_read': True},
        synchronize_session=False
    )

    db.session.commit()

    flash('All notifications marked as read!', 'success')

    return redirect(url_for('notifications'))


@app.route('/delete-notification/<int:notification_id>', methods=['POST'])
@login_required
def delete_notification(notification_id):

    notification = db.session.get(Notification, notification_id)

    if not notification:
        flash('Notification not found!', 'error')
        return redirect(url_for('notifications'))

    if notification.user_id != current_user.id:
        return "Access denied!", 403

    db.session.delete(notification)
    db.session.commit()

    flash('Notification deleted!', 'success')

    return redirect(url_for('notifications'))

@app.route('/notification-preferences', methods=['GET', 'POST'])
@login_required
def notification_preferences():

    if request.method == 'POST':

        current_user.notify_messages = 'notify_messages' in request.form
        current_user.notify_product_updates = 'notify_product_updates' in request.form
        current_user.notify_favourites = 'notify_favourites' in request.form

        db.session.commit()

        flash("Notification preferences updated successfully!", "success")

        return redirect(url_for('notification_preferences'))

    return render_template('notification_preferences.html')


@app.route('/privacy-settings', methods=['GET', 'POST'])
@login_required
def privacy_settings():

    if request.method == 'POST':

        current_user.profile_public = 'profile_public' in request.form

        db.session.commit()

        flash("Privacy settings updated successfully!", "success")

        return redirect(url_for('privacy_settings'))

    return render_template('privacy_settings.html')



@app.route('/blocked-users')
@login_required
def blocked_users():

    blocked_list = BlockedUser.query.filter_by(
        blocker_id=current_user.id
    ).order_by(BlockedUser.created_at.desc()).all()

    return render_template(
        'blocked_users.html',
        blocked_list=blocked_list
    )


@app.route('/unblock-user/<int:block_id>', methods=['POST'])
@login_required
def unblock_user(block_id):

    blocked_entry = BlockedUser.query.filter_by(
        id=block_id,
        blocker_id=current_user.id
    ).first()

    if not blocked_entry:
        flash("Blocked user not found.", "error")
        return redirect(url_for('blocked_users'))

    db.session.delete(blocked_entry)
    db.session.commit()

    flash("User unblocked successfully!", "success")

    return redirect(url_for('blocked_users'))

@app.route('/delete-account', methods=['GET', 'POST'])
@login_required
def delete_account():

    if request.method == 'POST':

        password = request.form.get('password', '')

        # Verify current password
        if not check_password_hash(current_user.password, password):
            flash("Incorrect password. Account was not deleted.", "error")
            return redirect(url_for('delete_account'))

        user_id = current_user.id

        try:
            # Find products owned by this user
            owned_products = Product.query.filter_by(
                seller_id=user_id
            ).all()

            product_ids = [p.id for p in owned_products]

            # Collect image filenames for later cleanup
            image_files = set()

            for product in owned_products:
                if product.image:
                    image_files.add(product.image)

                for product_image in product.images:
                    image_files.add(product_image.image_name)

            # Find conversations involving this user
            conversation_query = Conversation.query.filter(
                db.or_(
                    Conversation.buyer_id == user_id,
                    Conversation.seller_id == user_id,
                    Conversation.product_id.in_(product_ids)
                    if product_ids else db.false()
                )
            )

            conversation_ids = [
                c.id for c in conversation_query.all()
            ]

            # Delete related messages
            Message.query.filter(
                db.or_(
                    Message.sender_id == user_id,
                    Message.conversation_id.in_(conversation_ids)
                    if conversation_ids else db.false()
                )
            ).delete(synchronize_session=False)

            # Delete conversations
            if conversation_ids:
                Conversation.query.filter(
                    Conversation.id.in_(conversation_ids)
                ).delete(synchronize_session=False)

            # Delete transactions involving this user or their products
            transaction_filter = db.or_(
                MarketplaceTransaction.buyer_id == user_id,
                MarketplaceTransaction.seller_id == user_id
            )

            if product_ids:
                transaction_filter = db.or_(
                    transaction_filter,
                    MarketplaceTransaction.product_id.in_(product_ids)
                )

            MarketplaceTransaction.query.filter(
                transaction_filter
            ).delete(synchronize_session=False)

            # Delete reports submitted by this user
            Report.query.filter_by(
                reporter_id=user_id
            ).delete(synchronize_session=False)

            # Preserve other users' reports but remove references
            Report.query.filter_by(
                reported_user_id=user_id
            ).update(
                {Report.reported_user_id: None},
                synchronize_session=False
            )

            if product_ids:
                Report.query.filter(
                    Report.product_id.in_(product_ids)
                ).update(
                    {Report.product_id: None},
                    synchronize_session=False
                )

            # Delete blocked-user records
            BlockedUser.query.filter(
                db.or_(
                    BlockedUser.blocker_id == user_id,
                    BlockedUser.blocked_id == user_id
                )
            ).delete(synchronize_session=False)

            # Delete notifications
            Notification.query.filter_by(
                user_id=user_id
            ).delete(synchronize_session=False)

            # Delete favourites
            favourite_filter = Favourite.user_id == user_id

            if product_ids:
                favourite_filter = db.or_(
                    favourite_filter,
                    Favourite.product_id.in_(product_ids)
                )

            Favourite.query.filter(
                favourite_filter
            ).delete(synchronize_session=False)

            # Delete recently viewed records
            recent_filter = RecentlyViewed.user_id == user_id

            if product_ids:
                recent_filter = db.or_(
                    recent_filter,
                    RecentlyViewed.product_id.in_(product_ids)
                )

            RecentlyViewed.query.filter(
                recent_filter
            ).delete(synchronize_session=False)

            # Delete product view records
            view_filter = ProductView.viewer_id == user_id

            if product_ids:
                view_filter = db.or_(
                    view_filter,
                    ProductView.product_id.in_(product_ids)
                )

            ProductView.query.filter(
                view_filter
            ).delete(synchronize_session=False)

            # Delete user's products
            for product in owned_products:
                db.session.delete(product)

            # Save profile image filename
            profile_image = current_user.profile_image

            # Delete user account
            db.session.delete(current_user)
            db.session.commit()

            # Remove uploaded image files after successful deletion
            for filename in image_files:
                filepath = os.path.join(
                    app.config['UPLOAD_FOLDER'],
                    filename
                )

                if os.path.isfile(filepath):
                    os.remove(filepath)

            if profile_image:
                profile_path = os.path.join(
                    app.config['PROFILE_UPLOAD_FOLDER'],
                    profile_image
                )

                if os.path.isfile(profile_path):
                    os.remove(profile_path)

            logout_user()

            flash("Your account has been permanently deleted.", "success")
            return redirect(url_for('home'))

        except Exception as e:
            db.session.rollback()
            print("ACCOUNT DELETE ERROR:", e)

            flash("Account deletion failed. Please try again.", "error")
            return redirect(url_for('delete_account'))

    return render_template('delete_account.html')


@app.route('/change-phone', methods=['GET', 'POST'])
@login_required
def change_phone():

    if request.method == 'POST':

        new_phone = request.form.get('phone_number', '').strip()

        if not new_phone:
            flash("Please enter your new phone number.", "error")
            return redirect(url_for('change_phone'))

        if not new_phone.isdigit() or len(new_phone) != 10:
            flash("Please enter a valid 10-digit phone number.", "error")
            return redirect(url_for('change_phone'))

        existing_user = User.query.filter(
            User.phone_number == new_phone,
            User.id != current_user.id
        ).first()

        if existing_user:
            flash("This phone number is already registered.", "error")
            return redirect(url_for('change_phone'))

        current_user.phone_number = new_phone
        current_user.phone_verified = False

        db.session.commit()

        flash("Phone number updated successfully!", "success")
        return redirect(url_for('account_settings'))

    return render_template('change_phone.html')


@app.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():

    if request.method == 'POST':

        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')

        if not check_password_hash(current_user.password, current_password):
            flash("Current password is incorrect.", "error")
            return redirect(url_for('change_password'))

        if len(new_password) < 8:
            flash("New password must be at least 8 characters.", "error")
            return redirect(url_for('change_password'))

        if new_password != confirm_password:
            flash("New passwords do not match.", "error")
            return redirect(url_for('change_password'))

        current_user.password = generate_password_hash(new_password)

        db.session.commit()

        flash("Password updated successfully!", "success")

        return redirect(url_for('account_settings'))

    return render_template('change_password.html')


@app.route('/change-email', methods=['GET', 'POST'])
@login_required
def change_email():

    if request.method == 'POST':

        new_email = request.form.get('new_email', '').strip().lower()

        if not new_email:
            flash("Please enter a new email address.", "error")
            return redirect(url_for('change_email'))

        if new_email == current_user.email.lower():
            flash("This is already your current email.", "error")
            return redirect(url_for('change_email'))

        existing_user = User.query.filter(
            db.func.lower(User.email) == new_email
        ).first()

        if existing_user:
            flash("This email is already registered.", "error")
            return redirect(url_for('change_email'))

        otp = str(secrets.randbelow(900000) + 100000)

        current_user.pending_email = new_email

        current_user.change_email_otp_hash = hashlib.sha256(
            (otp + app.config['SECRET_KEY']).encode()
        ).hexdigest()

        current_user.change_email_otp_expiry = time.time() + 300

        db.session.commit()

        try:
            msg = MailMessage(
    subject="CampusKart - Email Change Verification",
    recipients=[new_email]
)
            msg.body = f"""
Hello {current_user.name},

Your OTP for changing your CampusKart email is: {otp}

This OTP is valid for 5 minutes.

If you did not request this change, ignore this email.
"""

            mail.send(msg)

            flash("OTP sent to your new email address.", "success")

            return redirect(url_for('verify_change_email'))

        except Exception as e:
            print("EMAIL ERROR:", e)

            current_user.pending_email = None
            current_user.change_email_otp_hash = None
            current_user.change_email_otp_expiry = None

            db.session.commit()

            flash("Could not send OTP. Please try again.", "error")

            return redirect(url_for('change_email'))

    return render_template('change_email.html')

@app.route('/verify-change-email', methods=['GET', 'POST'])
@login_required
def verify_change_email():

    if not current_user.pending_email:
        flash("No email change request found.", "error")
        return redirect(url_for('change_email'))

    if request.method == 'POST':

        otp = request.form.get('otp', '').strip()

        if not current_user.change_email_otp_hash:
            flash("Please request a new OTP.", "error")
            return redirect(url_for('change_email'))

        if time.time() > current_user.change_email_otp_expiry:
            flash("OTP has expired. Please request a new one.", "error")
            return redirect(url_for('change_email'))

        entered_hash = hashlib.sha256(
            (otp + app.config['SECRET_KEY']).encode()
        ).hexdigest()

        if entered_hash != current_user.change_email_otp_hash:
            flash("Invalid OTP. Please try again.", "error")
            return redirect(url_for('verify_change_email'))

        existing_user = User.query.filter(
            db.func.lower(User.email) == current_user.pending_email.lower()
        ).first()

        if existing_user:
            current_user.pending_email = None
            current_user.change_email_otp_hash = None
            current_user.change_email_otp_expiry = None

            db.session.commit()

            flash("This email is already registered.", "error")
            return redirect(url_for('change_email'))

        current_user.email = current_user.pending_email
        current_user.email_verified = True

        current_user.pending_email = None
        current_user.change_email_otp_hash = None
        current_user.change_email_otp_expiry = None

        db.session.commit()

        flash("Email address changed successfully!", "success")

        return redirect(url_for('account_settings'))

    return render_template('verify_change_email.html')


@app.route('/edit-profile', methods=['GET', 'POST'])
@login_required
def edit_profile():

    if request.method == 'POST':

        current_user.name = request.form.get('name')
        current_user.phone_number = request.form.get('phone_number')
        current_user.college_name = request.form.get('college_name')
        current_user.roll_number = request.form.get('roll_number')
        current_user.semester = request.form.get('semester')

                # Profile Image Upload
        file = request.files.get('profile_image')

        if file and file.filename:

            if not allowed_profile_file(file.filename):
                return "Invalid image format!", 400

            try:
                result = cloudinary.uploader.upload(
                    file,
                    folder="campuskart/profiles",
                    public_id=f"user_{current_user.id}_{secrets.token_hex(8)}",
                    resource_type="image"
                )

                image_url = result.get("secure_url")

                if not image_url:
                    raise Exception("Cloudinary upload failed")

                current_user.profile_image = image_url

            except Exception:
                db.session.rollback()
                app.logger.exception("Cloudinary profile upload failed")
                return "Profile image upload failed. Please try again.", 500

        db.session.commit()

        return redirect(url_for('profile'))

    return render_template(
        'edit_profile.html',
        user=current_user
    )

@app.template_global()
def profile_image_url(image):
    if not image:
        return ''

    if image.startswith(('http://', 'https://')):
        return image

    return url_for('static', filename='profile_uploads/' + image)

@app.route('/mark-sold/<int:product_id>', methods=['POST'])
@login_required
def mark_sold(product_id):

    product = db.session.get(Product, product_id)

    if not product:
        return "Product not found", 404

    if product.seller_id != current_user.id:
        return "Access denied!", 403

    product.is_sold = not product.is_sold
    db.session.commit()

    return redirect(url_for('my_listings'))

@app.route('/admin/products/<int:product_id>/toggle-delete', methods=['POST'])
@login_required
def admin_toggle_product_delete(product_id):

    if not current_user.is_admin:
        flash('Access denied! Admin only.', 'error')
        return redirect(url_for('home'))

    product = db.session.get(Product, product_id)

    if not product:
        flash('Product not found!', 'error')
        return redirect(url_for('admin_products'))

    product.is_deleted = not product.is_deleted

    db.session.commit()

    if product.is_deleted:
        flash('Product deleted successfully!', 'success')
    else:
        flash('Product restored successfully!', 'success')

    return redirect(url_for('admin_products'))


@app.route('/edit-listing/<int:product_id>', methods=['GET', 'POST'])
@login_required
def edit_listing(product_id):

    product = db.session.get(Product, product_id)

    if not product or product.is_deleted:
        return "Product not found", 404

    if product.seller_id != current_user.id:
        return "Access denied!", 403

    if request.method == 'POST':
        product.title = request.form.get('title')
        product.price = float(request.form.get('price'))
        product.category = request.form.get('category')
        product.description = request.form.get('description')

        db.session.commit()

        return redirect(url_for('my_listings'))

    return render_template(
        'edit_listing.html',
        product=product
    )

@app.route('/delete-listing/<int:product_id>', methods=['POST'])
@login_required
def delete_listing(product_id):

    product = db.session.get(Product, product_id)

    if not product:
        flash('Product not found!', 'error')
        return redirect(url_for('my_listings'))

    if product.seller_id != current_user.id:
        flash('Access denied!', 'error')
        return redirect(url_for('my_listings'))

    product.is_deleted = True

    db.session.commit()

    flash('Product deleted successfully!', 'success')

    return redirect(url_for('my_listings'))

@app.route('/restore-listing/<int:product_id>', methods=['POST'])
@login_required
def restore_listing(product_id):

    product = db.session.get(Product, product_id)

    if not product:
        flash('Product not found!', 'error')
        return redirect(url_for('my_listings'))

    if product.seller_id != current_user.id:
        flash('Access denied!', 'error')
        return redirect(url_for('my_listings'))

    product.is_deleted = False

    db.session.commit()

    flash('Product restored successfully!', 'success')

    return redirect(url_for('my_listings'))


# =====================================
# CHAT - COLLEGE SECURITY
# =====================================

@app.route('/chat/<int:conversation_id>', methods=['GET', 'POST'])
@login_required
def chat(conversation_id):

    conversation = db.session.get(Conversation, conversation_id)

    if not conversation:
        return "Conversation not found", 404

    # Check whether current user is buyer or seller
    if current_user.id not in (
        conversation.buyer_id,
        conversation.seller_id
    ):
        return "Access denied!", 403

    # Get product and users
    product = db.session.get(Product, conversation.product_id)

    if not product:
        return "Product not found", 404

    buyer = db.session.get(User, conversation.buyer_id)
    seller = db.session.get(User, conversation.seller_id)

    if not buyer or not seller:
        return "User not found", 404

    # College Security (case-insensitive + extra spaces ignored)
    current_college = (current_user.college_name or '').strip().lower()
    buyer_college = (buyer.college_name or '').strip().lower()
    seller_college = (seller.college_name or '').strip().lower()

    if not (
        current_college == buyer_college == seller_college
    ):
        return "Access denied! College mismatch.", 403

    if request.method == 'POST':

        content = request.form.get('content', '').strip()

        if content and len(content) <= 2000:

            message = Message(
                conversation_id=conversation.id,
                sender_id=current_user.id,
                content=content
            )

            db.session.add(message)
            db.session.commit()

        return redirect(
            url_for('chat', conversation_id=conversation.id)
        )

    messages = Message.query.filter_by(
        conversation_id=conversation.id
    ).order_by(Message.id.asc()).all()

    other_user_id = (
        conversation.seller_id
        if current_user.id == conversation.buyer_id
        else conversation.buyer_id
    )

    other_user = db.session.get(User, other_user_id)

    return render_template(
        'chat.html',
        conversation=conversation,
        messages=messages,
        other_user=other_user,
        product=product
    )


@app.route('/inbox')
@login_required
def inbox():

    conversations = Conversation.query.filter(
        db.or_(
            Conversation.buyer_id == current_user.id,
            Conversation.seller_id == current_user.id
        )
    ).order_by(Conversation.id.desc()).all()

    return render_template(
        'inbox.html',
        conversations=conversations
    )

# =====================================
# TEST EMAIL ROUTE
# =====================================

@app.route('/test-email')
def test_email():

    try:

        msg = Message(
            subject="CampusKart Email Test",
            recipients=[app.config['MAIL_USERNAME']],
            body="Congratulations! CampusKart Gmail connection is working."
        )

        mail.send(msg)

        return "Test email sent successfully!"

    except Exception as e:

        return f"Email Error: {str(e)}"


# =====================================
# RUN APPLICATION
# =====================================

@socketio.on('join_chat')
def handle_join_chat(data):
    if not current_user.is_authenticated:
        return

    conversation_id = data.get('conversation_id')

    conversation = db.session.get(Conversation, conversation_id)

    if not conversation:
        return

    if current_user.id not in (
        conversation.buyer_id,
        conversation.seller_id
    ):
        return

    join_room(str(conversation_id))


@socketio.on('send_message')
def handle_send_message(data):
    if not current_user.is_authenticated:
        return

    conversation_id = data.get('conversation_id')
    content = data.get('content', '').strip()

    if not content or len(content) > 2000:
        return

    conversation = db.session.get(Conversation, conversation_id)

    if not conversation:
        return

    if current_user.id not in (
        conversation.buyer_id,
        conversation.seller_id
    ):
        return

    recipient_id = (
    conversation.seller_id
    if current_user.id == conversation.buyer_id
    else conversation.buyer_id
)

    message = Message(
        conversation_id=conversation.id,
        sender_id=current_user.id,
        content=content
    )

    db.session.add(message)

    # Create notification for the receiver
    notification = Notification(
    user_id=recipient_id,
    title="New Message",
    message=f"{current_user.name} sent you a message.",
    is_read=False
     )

    db.session.add(notification)
    db.session.commit()
    emit('receive_message', {
        'content': message.content,
        'sender_id': current_user.id,
        'created_at': message.created_at.strftime('%I:%M %p')
    }, room=str(conversation_id))

if __name__ == '__main__':

    with app.app_context():
        db.create_all()

    socketio.run(app, debug=True)
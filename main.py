from flask import Flask, render_template, url_for, redirect, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin, login_user, LoginManager, login_required, logout_user, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField
from wtforms.validators import InputRequired, Length, ValidationError
from flask_bcrypt import Bcrypt

app=Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI']='sqlite:///database.db'
app.config['SECRET_KEY']='thisisasecretkey'
db=SQLAlchemy(app)
bcrypt=Bcrypt(app)

login_manager=LoginManager()
login_manager.init_app(app)
login_manager.login_view="login"

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# --- MODELS ---

class User(db.Model, UserMixin):
    id=db.Column(db.Integer, primary_key=True)
    username=db.Column(db.String(20), nullable=False, unique=True)
    email=db.Column(db.String(50), nullable=False, unique=True)
    password=db.Column(db.String(80), nullable=False)
    role=db.Column(db.String(30), default="user", nullable=False) # user, admin, freelancer
    location=db.Column(db.String(100), nullable=True)
    resume_link=db.Column(db.String(255), nullable=True)
    portfolio_link=db.Column(db.String(255), nullable=True)
    experience=db.Column(db.Text, nullable=True)
    profile_pic=db.Column(db.String(255), default='default.jpg', nullable=True)
    
    # Relationships
    event_offerings = db.relationship('EventOffering', backref='admin_user', lazy=True, cascade="all, delete-orphan")
    bookings_made = db.relationship('Booking', backref='user_client', lazy=True, foreign_keys='Booking.user_id', cascade="all, delete-orphan")
    bookings_received = db.relationship('Booking', backref='admin_receiver', lazy=True, foreign_keys='Booking.admin_id', cascade="all, delete-orphan")
    job_offerings = db.relationship('JobOffering', backref='admin_creator', lazy=True, cascade="all, delete-orphan")
    job_applications = db.relationship('JobApplication', backref='freelancer_applicant', lazy=True, cascade="all, delete-orphan")
    portfolio_images = db.relationship('PortfolioImage', backref='freelancer_owner', lazy=True, cascade="all, delete-orphan")

class PortfolioImage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    freelancer_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete="CASCADE"), nullable=False)
    image_filename = db.Column(db.String(255), nullable=False)


class EventOffering(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete="CASCADE"), nullable=False)
    event_type = db.Column(db.String(100), nullable=False) # e.g., wedding, funeral, birthday
    price = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text, nullable=True)


class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete="CASCADE"), nullable=False)
    admin_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete="CASCADE"), nullable=False)
    event_offering_id = db.Column(db.Integer, db.ForeignKey('event_offering.id', ondelete="CASCADE"), nullable=False)
    work_location = db.Column(db.String(100), nullable=True)
    no_of_days = db.Column(db.Integer, nullable=True)
    status = db.Column(db.String(20), default="pending", nullable=False) # pending, accepted, rejected
    
    # Relationships
    event_offering = db.relationship('EventOffering', backref=db.backref('bookings', lazy=True, cascade="all, delete-orphan"))

class JobOffering(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete="CASCADE"), nullable=False)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id', ondelete="CASCADE"), nullable=False)
    title = db.Column(db.String(100), nullable=False) # e.g., "Need 2 photographers"
    description = db.Column(db.Text, nullable=True)
    date = db.Column(db.String(20), nullable=True)
    no_of_days = db.Column(db.Integer, nullable=True)
    time = db.Column(db.String(20), nullable=True)
    location = db.Column(db.String(100), nullable=True)
    photographer_count = db.Column(db.Integer, default=0)
    video_count = db.Column(db.Integer, default=0)
    lightman_count = db.Column(db.Integer, default=0)
    additional_count = db.Column(db.Integer, default=0)
    
    # Relationships
    booking = db.relationship('Booking', backref=db.backref('job_offerings', lazy=True, cascade="all, delete-orphan"))

class JobApplication(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    freelancer_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete="CASCADE"), nullable=False)
    job_offering_id = db.Column(db.Integer, db.ForeignKey('job_offering.id', ondelete="CASCADE"), nullable=False)
    applied_profession = db.Column(db.String(50), nullable=True)
    status = db.Column(db.String(20), default="pending", nullable=False)
    
    # Relationships
    job_offering = db.relationship('JobOffering', backref=db.backref('applications', lazy=True, cascade="all, delete-orphan"))


# --- FORMS ---

class RegisterForm(FlaskForm):
    username=StringField(validators=[InputRequired(), Length(min=4, max=20)], render_kw={"placeholder": "Username"})
    email=StringField(validators=[InputRequired(), Length(min=4, max=50)], render_kw={"placeholder": "Email"})
    password=PasswordField(validators=[InputRequired(), Length(min=4, max=20)],render_kw={"placeholder": "Password"})
    role=SelectField('Role', choices=[('user', 'User'), ('admin', 'Admin'), ('freelancer', 'Freelancer')], default='user')
    submit=SubmitField("Register")

    def validate_username(self, username):
        existing_user_username=User.query.filter_by(username=username.data).first()
        if existing_user_username:
            raise ValidationError("Username already exists")

class LoginForm(FlaskForm):
    username=StringField(validators=[InputRequired(), Length(min=4, max=20)], render_kw={"placeholder": "Username"})
    password=PasswordField(validators=[InputRequired(), Length(min=4, max=20)],render_kw={"placeholder": "Password"})
    submit=SubmitField("Login")


from wtforms.validators import InputRequired, Length, ValidationError, Optional

# --- SETTINGS FORM ---
class SettingsForm(FlaskForm):
    username=StringField(validators=[Optional(), Length(min=4, max=20)], render_kw={"placeholder": "New Username"})
    password=PasswordField(validators=[Optional(), Length(min=4, max=20)], render_kw={"placeholder": "New Password"})
    role=SelectField('Role', choices=[('user', 'User'), ('admin', 'Admin'), ('freelancer', 'Freelancer')])
    location=StringField(validators=[Length(max=100)], render_kw={"placeholder": "Location (Optional)"})
    submit=SubmitField("Update Settings")

    def validate_username(self, username):
        if username.data != current_user.username:
            existing_user_username=User.query.filter_by(username=username.data).first()
            if existing_user_username:
                raise ValidationError("Username already exists")


# --- ROUTES ---

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/login', methods=['GET','POST'])
def login():
    form=LoginForm()
    if form.validate_on_submit():
        user=User.query.filter_by(username=form.username.data).first()
        if user:
            if bcrypt.check_password_hash(user.password, form.password.data):
                login_user(user)
                return redirect(url_for('page'))
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/create', methods=['GET','POST'])
def create():
    return render_template('create.html')

@app.route('/page', methods=['GET','POST'])
@login_required
def page():
    if current_user.role == 'admin':
        return redirect(url_for('admin_profile'))
    elif current_user.role == 'freelancer':
        return redirect(url_for('freelancer_profile'))
    else:
        return redirect(url_for('user_dashboard'))

@app.route('/user_dashboard', methods=['GET', 'POST'])
@login_required
def user_dashboard():
    if current_user.role != 'user':
        return redirect(url_for('page'))
    
    admin_query = request.args.get('search_admin', '')
    freelancer_query = request.args.get('search_freelancer', '')
    
    if admin_query:
        admins = User.query.filter(User.role == 'admin', User.username.ilike(f'%{admin_query}%')).all()
    else:
        admins = User.query.filter_by(role='admin').all()
        
    if freelancer_query:
        freelancers = User.query.filter(User.role == 'freelancer', User.username.ilike(f'%{freelancer_query}%')).all()
    else:
        freelancers = User.query.filter_by(role='freelancer').all()
    
    return render_template('userpage.html', admins=admins, freelancers=freelancers, admin_query=admin_query, freelancer_query=freelancer_query)

@app.route('/profile/<int:user_id>', methods=['GET'])
@login_required
def public_profile(user_id):
    user_profile = User.query.get_or_404(user_id)
    return render_template('public_profile.html', user_profile=user_profile)

@app.route('/user_search_events', methods=['GET'])
@login_required
def user_search_events():
    if current_user.role != 'user':
        return redirect(url_for('page'))
    
    query = request.args.get('search', '')
    if query:
        offerings = EventOffering.query.filter(EventOffering.event_type.ilike(f'%{query}%')).all()
    else:
        offerings = EventOffering.query.all()
    return render_template('user_search.html', offerings=offerings, query=query)

@app.route('/user_requests', methods=['GET'])
@login_required
def user_requests():
    if current_user.role != 'user':
        return redirect(url_for('page'))
    
    requests = Booking.query.filter_by(user_id=current_user.id).all()
    return render_template('user_requests.html', requests=requests)

@app.route('/admin_dashboard', methods=['GET', 'POST'])
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        return redirect(url_for('page'))
    
    return render_template('admin_dashboard.html')

@app.route('/admin_requests')
@login_required
def admin_requests():
    if current_user.role != 'admin':
        return redirect(url_for('page'))
    all_bookings = current_user.bookings_received
    return render_template('admin_requests.html', bookings=all_bookings)

@app.route('/admin_booked')
@login_required
def admin_booked():
    if current_user.role != 'admin':
        return redirect(url_for('page'))
    accepted_bookings = [b for b in current_user.bookings_received if b.status == 'accepted']
    return render_template('admin_booked.html', bookings=accepted_bookings)

@app.route('/admin_jobs')
@login_required
def admin_jobs():
    if current_user.role != 'admin':
        return redirect(url_for('page'))
    return render_template('admin_jobs.html')

@app.route('/freelancer_dashboard', methods=['GET', 'POST'])
@login_required
def freelancer_dashboard():
    if current_user.role != 'freelancer':
        return redirect(url_for('page'))
    
    all_jobs = JobOffering.query.all()
    return render_template('freelancer_dashboard.html', all_jobs=all_jobs)

@app.route('/freelancer_applications', methods=['GET'])
@login_required
def freelancer_applications():
    if current_user.role != 'freelancer':
        return redirect(url_for('page'))
    return render_template('freelancer_applications.html')

import os
from werkzeug.utils import secure_filename
import uuid

@app.route('/freelancer_profile', methods=['GET', 'POST'])
@login_required
def freelancer_profile():
    if current_user.role != 'freelancer':
        return redirect(url_for('page'))
    
    UPLOAD_FOLDER = os.path.join(app.root_path, 'static/uploads/portfolios')
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    
    if request.method == 'POST':
        # Update text fields
        current_user.experience = request.form.get('experience')
        
        # Handle Profile Picture
        profile_pic_file = request.files.get('profile_pic')
        if profile_pic_file and profile_pic_file.filename != '':
            ext = profile_pic_file.filename.split('.')[-1]
            pic_filename = f"profile_{current_user.id}_{uuid.uuid4().hex[:8]}.{ext}"
            profile_pic_file.save(os.path.join(UPLOAD_FOLDER, pic_filename))
            current_user.profile_pic = pic_filename

        # Handle Portfolio Images (max 4 total limit check could be done here or in UI)
        portfolio_files = request.files.getlist('portfolio_images')
        for file in portfolio_files:
            if file and file.filename != '':
                # Only add if under 4 images
                if len(current_user.portfolio_images) >= 4:
                    flash("You can only upload a maximum of 4 portfolio images.", "error")
                    break
                ext = file.filename.split('.')[-1]
                img_filename = f"portfolio_{current_user.id}_{uuid.uuid4().hex[:8]}.{ext}"
                file.save(os.path.join(UPLOAD_FOLDER, img_filename))
                new_image = PortfolioImage(freelancer_id=current_user.id, image_filename=img_filename)
                db.session.add(new_image)

        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('freelancer_profile'))

    # Compute freelancer analytics
    apps = current_user.job_applications
    total_applications = len(apps)
    pending_applications = sum(1 for a in apps if a.status == 'pending')
    accepted_applications = sum(1 for a in apps if a.status == 'accepted')
    rejected_applications = sum(1 for a in apps if a.status == 'rejected')

    stats = {
        'total_applications': total_applications,
        'pending_applications': pending_applications,
        'accepted_applications': accepted_applications,
        'rejected_applications': rejected_applications,
    }

    return render_template('freelancer_profile.html', stats=stats)

@app.route('/delete_portfolio_image/<int:image_id>', methods=['POST'])
@login_required
def delete_portfolio_image(image_id):
    if current_user.role not in ['freelancer', 'admin']:
        return redirect(url_for('page'))
    image = PortfolioImage.query.get_or_404(image_id)
    if image.freelancer_id == current_user.id:
        file_path = os.path.join(app.root_path, 'static/uploads/portfolios', image.image_filename)
        if os.path.exists(file_path):
            os.remove(file_path)
        db.session.delete(image)
        db.session.commit()
    
    if current_user.role == 'admin':
        return redirect(url_for('admin_profile'))
    return redirect(url_for('freelancer_profile'))

@app.route('/admin_profile', methods=['GET', 'POST'])
@login_required
def admin_profile():
    if current_user.role != 'admin':
        return redirect(url_for('page'))
    
    UPLOAD_FOLDER = os.path.join(app.root_path, 'static/uploads/portfolios')
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    
    if request.method == 'POST':
        # Update text fields
        current_user.experience = request.form.get('experience')
        
        # Handle Profile Picture
        profile_pic_file = request.files.get('profile_pic')
        if profile_pic_file and profile_pic_file.filename != '':
            ext = profile_pic_file.filename.split('.')[-1]
            pic_filename = f"profile_{current_user.id}_{uuid.uuid4().hex[:8]}.{ext}"
            profile_pic_file.save(os.path.join(UPLOAD_FOLDER, pic_filename))
            current_user.profile_pic = pic_filename

        # Handle Portfolio Images
        portfolio_files = request.files.getlist('portfolio_images')
        for file in portfolio_files:
            if file and file.filename != '':
                if len(current_user.portfolio_images) >= 4:
                    flash("You can only upload a maximum of 4 portfolio images.", "error")
                    break
                ext = file.filename.split('.')[-1]
                img_filename = f"portfolio_{current_user.id}_{uuid.uuid4().hex[:8]}.{ext}"
                file.save(os.path.join(UPLOAD_FOLDER, img_filename))
                new_image = PortfolioImage(freelancer_id=current_user.id, image_filename=img_filename)
                db.session.add(new_image)

        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('admin_profile'))

    # Compute analytics
    bookings = current_user.bookings_received
    total_bookings = len(bookings)
    pending_bookings = sum(1 for b in bookings if b.status == 'pending')
    accepted_bookings = sum(1 for b in bookings if b.status == 'accepted')
    rejected_bookings = sum(1 for b in bookings if b.status == 'rejected')
    total_jobs = len(current_user.job_offerings)
    total_applicants = sum(len(j.applications) for j in current_user.job_offerings)

    stats = {
        'total_bookings': total_bookings,
        'pending_bookings': pending_bookings,
        'accepted_bookings': accepted_bookings,
        'rejected_bookings': rejected_bookings,
        'total_jobs': total_jobs,
        'total_applicants': total_applicants,
    }

    return render_template('admin_profile.html', stats=stats)

@app.route('/register', methods=['GET','POST'])
def register():
    form=RegisterForm()
    if form.validate_on_submit():
        hashed_password=bcrypt.generate_password_hash(form.password.data)
        new_user=User(username=form.username.data, email=form.email.data, password=hashed_password, role=form.role.data)
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    form = SettingsForm()

    if request.method == 'POST':
        username = request.form.get('username') or (form.username.data if form.validate() else None)
        password = request.form.get('password') or (form.password.data if form.validate() else None)
        role = request.form.get('role') or (form.role.data if form.validate() else None)
        location = request.form.get('location') or (form.location.data if form.validate() else None)

        if username and username != current_user.username:
            existing = User.query.filter_by(username=username).first()
            if existing:
                flash("Username already exists", "error")
                return redirect(request.referrer or url_for('page'))
            current_user.username = username

        if password and password.strip() != "":
            current_user.password = bcrypt.generate_password_hash(password)

        if location is not None:
            current_user.location = location

        if role and role != current_user.role:
            # Delete associated records
            EventOffering.query.filter_by(admin_id=current_user.id).delete()
            JobOffering.query.filter_by(admin_id=current_user.id).delete()
            Booking.query.filter((Booking.user_id == current_user.id) | (Booking.admin_id == current_user.id)).delete()
            JobApplication.query.filter_by(freelancer_id=current_user.id).delete()
            # Reset profile details
            current_user.location = None
            current_user.resume_link = None
            current_user.portfolio_link = None
            current_user.experience = None
            current_user.role = role
            flash('Role changed successfully. Previous data was wiped.', 'success')
        else:
            flash('Settings updated successfully', 'success')

        db.session.commit()
        return redirect(request.referrer or url_for('page'))

    elif request.method == 'GET':
        form.role.data = current_user.role
        form.location.data = current_user.location

    return render_template('settings.html', form=form)

@app.route('/delete_account', methods=['POST'])
@login_required
def delete_account():
    user = User.query.get(current_user.id)
    db.session.delete(user)
    db.session.commit()
    return redirect(url_for('home'))

@app.route('/add_offering', methods=['POST'])
@login_required
def add_offering():
    if current_user.role != 'admin':
        return redirect(url_for('page'))
    
    event_type = request.form.get('event_type')
    price = request.form.get('price')
    description = request.form.get('description')
    
    if event_type and price:
        new_offering = EventOffering(admin_id=current_user.id, event_type=event_type, price=float(price), description=description)
        db.session.add(new_offering)
        db.session.commit()
    
    return redirect(url_for('admin_dashboard'))

@app.route('/delete_offering/<int:offering_id>', methods=['POST'])
@login_required
def delete_offering(offering_id):
    offering = EventOffering.query.get_or_404(offering_id)
    if offering.admin_id == current_user.id:
        db.session.delete(offering)
        db.session.commit()
    return redirect(url_for('admin_dashboard'))

@app.route('/book_service/<int:offering_id>', methods=['POST'])
@login_required
def book_service(offering_id):
    if current_user.role != 'user':
        return redirect(url_for('page'))
    
    offering = EventOffering.query.get_or_404(offering_id)
    work_location = request.form.get('work_location')
    no_of_days = request.form.get('no_of_days')
    new_booking = Booking(user_id=current_user.id, admin_id=offering.admin_id, event_offering_id=offering.id, work_location=work_location, no_of_days=no_of_days)
    db.session.add(new_booking)
    db.session.commit()
    
    flash('Booking placed successfully!', 'success')
    return redirect(url_for('user_dashboard'))

@app.route('/delete_request/<int:request_id>', methods=['POST'])
@login_required
def delete_request(request_id):
    if current_user.role != 'user':
        return redirect(url_for('page'))
    
    booking = Booking.query.get_or_404(request_id)
    if booking.user_id == current_user.id:
        db.session.delete(booking)
        db.session.commit()
        flash('Request deleted successfully!', 'success')
    
    return redirect(url_for('user_requests'))

@app.route('/update_booking/<int:booking_id>-<string:status>', methods=['POST'])
@login_required
def update_booking(booking_id, status):
    booking = Booking.query.get_or_404(booking_id)
    if booking.admin_id == current_user.id and status in ['accepted', 'rejected']:
        booking.status = status
        db.session.commit()
    return redirect(url_for('admin_dashboard'))

@app.route('/update_application/<int:app_id>-<string:status>', methods=['POST'])
@login_required
def update_application(app_id, status):
    application = JobApplication.query.get_or_404(app_id)
    job_offering = application.job_offering
    
    if job_offering.admin_id == current_user.id and status in ['accepted', 'rejected']:
        application.status = status
        db.session.commit()
        flash(f'Application {status} successfully.', 'success')
        
    return redirect(url_for('admin_jobs'))

@app.route('/post_job/<int:booking_id>', methods=['POST'])
@login_required
def post_job(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.admin_id == current_user.id and booking.status == 'accepted':
        title = request.form.get('title')
        description = request.form.get('description')
        date = request.form.get('date')
        time = request.form.get('time')
        location = request.form.get('location')
        no_of_days = request.form.get('no_of_days')
        photographer_count = request.form.get('photographer_count', type=int, default=0)
        video_count = request.form.get('video_count', type=int, default=0)
        lightman_count = request.form.get('lightman_count', type=int, default=0)
        
        if title:
            new_job = JobOffering(
                admin_id=current_user.id, booking_id=booking.id, title=title, description=description,
                date=date, time=time, location=location, no_of_days=no_of_days,
                photographer_count=photographer_count, video_count=video_count,
                lightman_count=lightman_count
            )
            db.session.add(new_job)
            db.session.commit()
            flash('Job posted successfully!', 'success')
    return redirect(url_for('admin_jobs'))

@app.route('/delete_job/<int:job_id>', methods=['POST'])
@login_required
def delete_job(job_id):
    job = JobOffering.query.get_or_404(job_id)
    if job.admin_id == current_user.id:
        db.session.delete(job)
        db.session.commit()
    return redirect(url_for('admin_jobs'))

@app.route('/apply_job/<int:job_id>', methods=['POST'])
@login_required
def apply_job(job_id):
    if current_user.role != 'freelancer':
        return redirect(url_for('page'))
    
    job_offering = JobOffering.query.get_or_404(job_id)
    applied_profession = request.form.get('applied_profession')
    
    existing_app = JobApplication.query.filter_by(freelancer_id=current_user.id, job_offering_id=job_id).first()
    
    if not existing_app and applied_profession:
        new_app = JobApplication(freelancer_id=current_user.id, job_offering_id=job_id, applied_profession=applied_profession)
        db.session.add(new_app)
        db.session.commit()
        flash('Successfully applied for the job!', 'success')
        
    return redirect(url_for('freelancer_dashboard'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from apscheduler.schedulers.background import BackgroundScheduler

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'  # change this later!
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///task_scheduler.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# -----------------------------
# Email configuration (direct setup for Gmail)
# -----------------------------
MAIL_SERVER = "smtp.gmail.com"
MAIL_PORT = 587
MAIL_USERNAME = "vanjiveera0432@gmail.com"       # your Gmail
MAIL_PASSWORD = "faxm pdmj jvet kmgr"            # your App Password
MAIL_USE_TLS = True
MAIL_DEFAULT_SENDER = MAIL_USERNAME

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# -----------------------------
# Models
# -----------------------------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    tasks = db.relationship('Task', backref='user', lazy=True, cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)
    due_date = db.Column(db.DateTime, nullable=True)
    remind_at = db.Column(db.DateTime, nullable=True)
    completed = db.Column(db.Boolean, default=False)
    reminded = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# -----------------------------
# Email helper
# -----------------------------
def send_email(subject, recipient, body):
    msg = MIMEText(body)
    msg['Subject'] = subject
    msg['From'] = MAIL_DEFAULT_SENDER
    msg['To'] = recipient

    try:
        server = smtplib.SMTP(MAIL_SERVER, MAIL_PORT)
        if MAIL_USE_TLS:
            server.starttls()
        server.login(MAIL_USERNAME, MAIL_PASSWORD)
        server.sendmail(MAIL_DEFAULT_SENDER, [recipient], msg.as_string())
        server.quit()
        print("✅ Email sent successfully")
    except Exception as e:
        print(f"❌ Email send failed: {e}")

# -----------------------------
# Reminder job
# -----------------------------
def check_reminders():
    now = datetime.utcnow()
    due_tasks = Task.query.filter(
        Task.remind_at.isnot(None),
        Task.remind_at <= now,
        Task.reminded == False,
        Task.completed == False
    ).all()
    for t in due_tasks:
        user = t.user
        if user and user.email:
            send_email(
                subject=f"Reminder: {t.title}",
                recipient=user.email,
                body=f"Hi, this is your reminder for task '{t.title}'.\n\nDetails:\n{t.description or '(no description)'}\nDue: {t.due_date}\n\n— Task Scheduler"
            )
        t.reminded = True
    if due_tasks:
        db.session.commit()

scheduler = BackgroundScheduler(daemon=True)
scheduler.add_job(check_reminders, 'interval', minutes=1)
scheduler.start()

# -----------------------------
# Routes
# -----------------------------
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return redirect(url_for('register'))
        user = User(email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash('Registration successful. Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            flash('Welcome back!', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid credentials.', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out.', 'info')
    return redirect(url_for('home'))

@app.route('/dashboard')
@login_required
def dashboard():
    q = request.args.get('q', '').strip()
    if q:
        tasks = Task.query.filter(Task.user_id==current_user.id, Task.title.ilike(f'%{q}%')).order_by(Task.created_at.desc()).all()
    else:
        tasks = Task.query.filter_by(user_id=current_user.id).order_by(Task.created_at.desc()).all()
    return render_template('dashboard.html', tasks=tasks, q=q)

@app.route('/task/new', methods=['GET', 'POST'])
@login_required
def task_new():
    if request.method == 'POST':
        title = request.form['title'].strip()
        description = request.form.get('description', '').strip()
        due_date_str = request.form.get('due_date', '').strip()
        remind_at_str = request.form.get('remind_at', '').strip()

        due_date = datetime.fromisoformat(due_date_str) if due_date_str else None
        remind_at = datetime.fromisoformat(remind_at_str) if remind_at_str else None

        task = Task(title=title, description=description, due_date=due_date, remind_at=remind_at, user_id=current_user.id)
        db.session.add(task)
        db.session.commit()
        flash('Task created.', 'success')
        return redirect(url_for('dashboard'))
    return render_template('task_form.html', action='Create', task=None)

@app.route('/task/<int:task_id>/edit', methods=['GET', 'POST'])
@login_required
def task_edit(task_id):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    if request.method == 'POST':
        task.title = request.form['title'].strip()
        task.description = request.form.get('description', '').strip()
        due_date_str = request.form.get('due_date', '').strip()
        remind_at_str = request.form.get('remind_at', '').strip()
        task.due_date = datetime.fromisoformat(due_date_str) if due_date_str else None
        task.remind_at = datetime.fromisoformat(remind_at_str) if remind_at_str else None
        task.reminded = False  # reset reminder if changed
        db.session.commit()
        flash('Task updated.', 'success')
        return redirect(url_for('dashboard'))
    return render_template('task_form.html', action='Update', task=task)

@app.route('/task/<int:task_id>/delete', methods=['POST'])
@login_required
def task_delete(task_id):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    db.session.delete(task)
    db.session.commit()
    flash('Task deleted.', 'info')
    return redirect(url_for('dashboard'))

@app.route('/task/<int:task_id>/toggle-complete', methods=['POST'])
@login_required
def toggle_complete(task_id):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    task.completed = not task.completed
    db.session.commit()

    # Send email on completion
    if task.completed:
        send_email(
            subject=f"Task Completed: {task.title}",
            recipient=current_user.email,
            body=f"Great job! You've completed the task '{task.title}'.\n\n— Task Scheduler"
        )
        flash('Task marked as completed and email sent.', 'success')
    else:
        flash('Task marked as not completed.', 'warning')
    return redirect(url_for('dashboard'))

# -----------------------------
# CLI helper to init DB
# -----------------------------
@app.cli.command('init-db')
def init_db_command():
    db.create_all()
    print('Initialized the database.')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)

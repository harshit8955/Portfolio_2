from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from .extensions import db, login_manager

class TimestampMixin:
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

class Admin(UserMixin, TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False, default="")
    active = db.Column(db.Boolean, default=True, nullable=False)
    def set_password(self, password): self.password_hash = generate_password_hash(password)
    def check_password(self, password): return check_password_hash(self.password_hash, password)

class Profile(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True); name = db.Column(db.String(120), nullable=False)
    title = db.Column(db.String(180)); bio = db.Column(db.Text); email = db.Column(db.String(255))
    phone = db.Column(db.String(50)); location = db.Column(db.String(120)); avatar = db.Column(db.String(255))
    resume = db.Column(db.String(255)); github = db.Column(db.String(255)); linkedin = db.Column(db.String(255))

class Project(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True); title = db.Column(db.String(180), nullable=False)
    slug = db.Column(db.String(200), unique=True, nullable=False); description = db.Column(db.Text)
    tech_stack = db.Column(db.String(500)); image = db.Column(db.String(255)); url = db.Column(db.String(500))
    github_url = db.Column(db.String(500)); featured = db.Column(db.Boolean, default=False); published = db.Column(db.Boolean, default=True)
    sort_order = db.Column(db.Integer, default=0)

class Skill(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True); name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(120)); proficiency = db.Column(db.Integer, default=80); sort_order = db.Column(db.Integer, default=0)

class Experience(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True); company = db.Column(db.String(180), nullable=False)
    role = db.Column(db.String(180), nullable=False); location = db.Column(db.String(120)); start_date = db.Column(db.String(30)); end_date = db.Column(db.String(30))
    description = db.Column(db.Text); sort_order = db.Column(db.Integer, default=0)

class Education(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True); institution = db.Column(db.String(180), nullable=False)
    degree = db.Column(db.String(180), nullable=False); start_date = db.Column(db.String(30)); end_date = db.Column(db.String(30)); description = db.Column(db.Text)

class Message(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True); name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False); subject = db.Column(db.String(255)); body = db.Column(db.Text, nullable=False)
    read = db.Column(db.Boolean, default=False)

class Feedback(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True); name = db.Column(db.String(120)); email = db.Column(db.String(255))
    rating = db.Column(db.Integer, default=5); comment = db.Column(db.Text, nullable=False); approved = db.Column(db.Boolean, default=False)

class Setting(db.Model):
    id = db.Column(db.Integer, primary_key=True); key = db.Column(db.String(120), unique=True, nullable=False); value = db.Column(db.Text, default="")

@login_manager.user_loader
def load_user(user_id): return db.session.get(Admin, int(user_id))

import os, smtplib
from email.message import EmailMessage
from uuid import uuid4
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, send_from_directory, Response
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
from .extensions import db
from .models import Admin, Profile, Project, Skill, Experience, Education, Message, Feedback, Setting
from .forms import LoginForm, ContactForm, FeedbackForm

main = Blueprint("main", __name__)
auth = Blueprint("auth", __name__)
admin = Blueprint("admin", __name__)

def profile(): return Profile.query.first() or Profile(name="Your Name", title="Developer")

@main.route("/")
def home():
    return render_template("public/home.html", profile=profile(), projects=Project.query.filter_by(published=True).order_by(Project.sort_order, Project.id).all(),
                           skills=Skill.query.order_by(Skill.sort_order, Skill.id).all(), experience=Experience.query.order_by(Experience.sort_order, Experience.id).all(),
                           education=Education.query.order_by(Education.id.desc()).all(), feedback=Feedback.query.filter_by(approved=True).order_by(Feedback.id.desc()).all())

@main.route("/contact", methods=["GET", "POST"])
def contact():
    form = ContactForm()
    if form.validate_on_submit():
        message = Message(name=form.name.data, email=form.email.data, subject=form.subject.data, body=form.body.data); db.session.add(message); db.session.commit()
        _send_mail(message); flash("Thanks! Your message has been sent.", "success"); return redirect(url_for("main.contact"))
    return render_template("public/contact.html", form=form)

@main.route("/feedback", methods=["GET", "POST"])
def feedback():
    form = FeedbackForm()
    if form.validate_on_submit():
        db.session.add(Feedback(name=form.name.data, email=form.email.data, rating=form.rating.data, comment=form.comment.data)); db.session.commit()
        flash("Thank you for your feedback. It will appear after approval.", "success"); return redirect(url_for("main.feedback"))
    return render_template("public/feedback.html", form=form)

@main.route("/uploads/<path:filename>")
def uploads(filename): return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)
@main.route("/robots.txt")
def robots(): return Response(f"User-agent: *\nAllow: /\nSitemap: {url_for('main.sitemap', _external=True)}\n", mimetype="text/plain")
@main.route("/sitemap.xml")
def sitemap(): return Response(render_template("public/sitemap.xml"), mimetype="application/xml")

@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated: return redirect(url_for("admin.dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        user = Admin.query.filter_by(email=form.email.data.lower().strip(), active=True).first()
        if user and user.check_password(form.password.data): login_user(user); return redirect(request.args.get("next") or url_for("admin.dashboard"))
        flash("Invalid email or password.", "error")
    return render_template("public/login.html", form=form)
@auth.route("/logout")
@login_required
def logout(): logout_user(); return redirect(url_for("main.home"))

MODEL_MAP = {"projects": Project, "skills": Skill, "experience": Experience, "education": Education}
@admin.before_request
def protect(): 
    if not current_user.is_authenticated: return redirect(url_for("auth.login", next=request.url))
@admin.route("/")
def dashboard():
    counts = {key: model.query.count() for key, model in {**MODEL_MAP, "messages": Message, "feedback": Feedback}.items()}
    return render_template("admin/dashboard.html", counts=counts, recent_messages=Message.query.order_by(Message.id.desc()).limit(5).all())

def _save_upload(file):
    if not file or not file.filename: return None
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in current_app.config["ALLOWED_EXTENSIONS"]: raise ValueError("File type is not allowed.")
    name = f"{uuid4().hex}.{ext}"; file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], name)); return name

@admin.route("/profile", methods=["GET", "POST"])
def profile_edit():
    item = Profile.query.first() or Profile(name=""); form = ContactForm() # CSRF-protected simple custom update below
    if request.method == "POST":
        for field in ("name","title","bio","email","phone","location","github","linkedin"): setattr(item, field, request.form.get(field, "").strip())
        try:
            for field in ("avatar","resume"):
                upload = _save_upload(request.files.get(field))
                if upload: setattr(item, field, upload)
            db.session.add(item); db.session.commit(); flash("Profile saved.", "success")
        except ValueError as exc: flash(str(exc), "error")
        return redirect(url_for("admin.profile_edit"))
    return render_template("admin/profile.html", item=item)

@admin.route("/<kind>", methods=["GET","POST"])
def crud(kind):
    model = MODEL_MAP.get(kind)
    if not model: return "Not found", 404
    if request.method == "POST":
        item = model()
        for column in model.__table__.columns:
            key = column.name
            if key in ("id","created_at","updated_at"): continue
            value = request.form.get(key)
            if isinstance(getattr(column, "type", None).__class__, type) and value == "on": value = True
            if column.type.python_type is bool: value = key in request.form
            elif column.type.python_type is int and value: value = int(value)
            if value is not None: setattr(item, key, value)
        if model is Project and not item.slug: item.slug = item.title.lower().replace(" ", "-")
        db.session.add(item); db.session.commit(); flash("Saved.", "success"); return redirect(url_for("admin.crud", kind=kind))
    return render_template("admin/crud.html", kind=kind, items=model.query.order_by(model.id.desc()).all(), columns=[c.name for c in model.__table__.columns if c.name not in ("id","created_at","updated_at")])

@admin.post("/<kind>/<int:item_id>/delete")
def delete(kind, item_id):
    model = MODEL_MAP.get(kind)
    if not model: return "Not found", 404
    item = db.session.get(model, item_id)
    if item: db.session.delete(item); db.session.commit()
    return redirect(url_for("admin.crud", kind=kind))

@admin.route("/messages")
def messages(): return render_template("admin/messages.html", messages=Message.query.order_by(Message.id.desc()).all())
@admin.post("/messages/<int:item_id>/read")
def mark_read(item_id):
    item = db.session.get(Message, item_id)
    if item: item.read = True; db.session.commit()
    return redirect(url_for("admin.messages"))
@admin.route("/feedback")
def feedback_admin(): return render_template("admin/feedback.html", items=Feedback.query.order_by(Feedback.id.desc()).all())
@admin.post("/feedback/<int:item_id>/approve")
def approve(item_id):
    item = db.session.get(Feedback, item_id)
    if item: item.approved = True; db.session.commit()
    return redirect(url_for("admin.feedback_admin"))
@admin.route("/settings", methods=["GET","POST"])
def settings():
    if request.method == "POST":
        for key, value in request.form.items():
            if key == "csrf_token": continue
            setting = Setting.query.filter_by(key=key).first() or Setting(key=key); setting.value = value; db.session.add(setting)
        db.session.commit(); flash("Settings saved.", "success")
    return render_template("admin/settings.html", settings=Setting.query.all())

def _send_mail(message):
    if not current_app.config["MAIL_SERVER"]: return
    mail = EmailMessage(); mail["Subject"] = message.subject or "Portfolio contact"; mail["From"] = current_app.config["MAIL_DEFAULT_SENDER"] or message.email; mail["To"] = current_app.config["MAIL_DEFAULT_SENDER"]; mail.set_content(f"{message.name} <{message.email}> wrote:\n\n{message.body}")
    with smtplib.SMTP(current_app.config["MAIL_SERVER"], current_app.config["MAIL_PORT"]) as smtp:
        if current_app.config["MAIL_USE_TLS"]: smtp.starttls()
        if current_app.config["MAIL_USERNAME"]: smtp.login(current_app.config["MAIL_USERNAME"], current_app.config["MAIL_PASSWORD"])
        smtp.send_message(mail)

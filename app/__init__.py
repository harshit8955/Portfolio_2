import os
from pathlib import Path
from flask import Flask
from dotenv import load_dotenv
from .extensions import csrf, db, login_manager, migrate

def create_app(test_config=None):
    load_dotenv()
    app = Flask(__name__, instance_relative_config=True)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY", "dev-only-change-me"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///portfolio.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        ADMIN_EMAIL=os.getenv("ADMIN_EMAIL", "admin@example.com"),
        ADMIN_PASSWORD=os.getenv("ADMIN_PASSWORD", "change-me"),
        UPLOAD_FOLDER=os.getenv("UPLOAD_FOLDER", str(Path(app.root_path) / "static" / "uploads")),
        MAX_CONTENT_LENGTH=8 * 1024 * 1024,
        ALLOWED_EXTENSIONS={"png", "jpg", "jpeg", "gif", "webp", "pdf"},
        MAIL_SERVER=os.getenv("MAIL_SERVER", ""),
        MAIL_PORT=int(os.getenv("MAIL_PORT", "587")),
        MAIL_USE_TLS=os.getenv("MAIL_USE_TLS", "true").lower() == "true",
        MAIL_USERNAME=os.getenv("MAIL_USERNAME", ""),
        MAIL_PASSWORD=os.getenv("MAIL_PASSWORD", ""),
        MAIL_DEFAULT_SENDER=os.getenv("MAIL_DEFAULT_SENDER", ""),
    )
    if test_config:
        app.config.update(test_config)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    db.init_app(app); login_manager.init_app(app); migrate.init_app(app, db); csrf.init_app(app)
    from . import models
    from .routes import main, auth, admin
    app.register_blueprint(main)
    app.register_blueprint(auth)
    app.register_blueprint(admin, url_prefix="/admin")
    @app.context_processor
    def globals():
        from .models import Setting
        settings = {s.key: s.value for s in Setting.query.all()} if db.session else {}
        return {"site_settings": settings}
    @app.errorhandler(413)
    def too_large(_): return "Uploaded file is too large (8 MB maximum).", 413
    return app

import mimetypes
import os
import re
import tempfile
import urllib.error
import urllib.request
import uuid
from functools import wraps
from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from db import DB_ENGINE, execute, init_db, query_all, query_one, to_bool

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BUNDLED_UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")
UPLOAD_DIR = (
    os.path.join(tempfile.gettempdir(), "uploads")
    if os.environ.get("VERCEL")
    else BUNDLED_UPLOAD_DIR
)
os.makedirs(UPLOAD_DIR, exist_ok=True)

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
SUPABASE_BUCKET = os.environ.get("SUPABASE_BUCKET", "portfolio-assets").strip() or "portfolio-assets"

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif", "svg", "pdf"}

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-in-production-hs2026")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # 8 MB upload limit
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
if os.environ.get("VERCEL"):
    app.config["SESSION_COOKIE_SECURE"] = True

_DB_INITIALIZED = False
_DB_INIT_ERROR = None


def ensure_db():
    global _DB_INITIALIZED, _DB_INIT_ERROR
    if _DB_INITIALIZED:
        return
    try:
        init_db()
        _DB_INITIALIZED = True
        _DB_INIT_ERROR = None
    except Exception as exc:
        _DB_INIT_ERROR = f"{type(exc).__name__}: {exc}"
        print(f"[WARN] init_db failed: {_DB_INIT_ERROR}")


ensure_db()


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _upload_to_supabase_storage(file_bytes: bytes, object_name: str, content_type: str):
    """Upload bytes to Supabase Storage when configured; return public URL or None."""
    if not (SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY):
        return None
    endpoint = f"{SUPABASE_URL}/storage/v1/object/{SUPABASE_BUCKET}/{object_name}"
    req = urllib.request.Request(
        endpoint,
        data=file_bytes,
        method="POST",
        headers={
            "Authorization": f"Bearer {SUPABASE_SERVICE_ROLE_KEY}",
            "apikey": SUPABASE_SERVICE_ROLE_KEY,
            "Content-Type": content_type or "application/octet-stream",
            "x-upsert": "true",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        if resp.status not in (200, 201):
            raise RuntimeError(f"Supabase Storage returned HTTP {resp.status}")
    return f"{SUPABASE_URL}/storage/v1/object/public/{SUPABASE_BUCKET}/{object_name}"


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_id"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Unauthorized"}), 401
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper


# ---------- Public Views ----------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/static/uploads/<path:filename>")
def uploaded_file(filename):
    primary = os.path.join(UPLOAD_DIR, filename)
    if os.path.isfile(primary):
        return send_from_directory(UPLOAD_DIR, filename)
    return send_from_directory(BUNDLED_UPLOAD_DIR, filename)


# ---------- Health Check ----------
@app.before_request
def _ensure_db_before_request():
    if request.path.startswith("/static/") or request.path == "/api/health":
        return
    ensure_db()


@app.errorhandler(500)
def handle_500(exc):
    orig = getattr(exc, "original_exception", exc)
    err_info = f"{type(orig).__name__}: {orig}"
    print(f"[ERROR] 500 on {request.path}: {err_info}")
    if request.path.startswith("/api/"):
        return jsonify({
            "ok": False,
            "error": "Internal server error",
            "database": DB_ENGINE,
            "detail": err_info,
        }), 500
    return f"<h1>500 Internal Server Error</h1><p>Database: {DB_ENGINE}</p><p>Check /api/health for details.</p>", 500


@app.route("/api/health")
def api_health():
    ensure_db()
    has_db_url = bool(
        os.environ.get("DATABASE_URL")
        or os.environ.get("POSTGRES_URL")
        or os.environ.get("SUPABASE_DB_URL")
    )
    try:
        query_one("SELECT 1 AS ok")
        admin_exists = bool(query_one("SELECT id FROM admins LIMIT 1"))
        return jsonify({
            "ok": True,
            "database": DB_ENGINE,
            "db_initialized": _DB_INITIALIZED,
            "admin_seeded": admin_exists,
            "has_database_url": has_db_url,
            "storage": "Supabase Storage" if (SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY) else "Local",
        })
    except Exception as exc:
        return jsonify({
            "ok": False,
            "database": DB_ENGINE,
            "db_initialized": _DB_INITIALIZED,
            "init_error": _DB_INIT_ERROR,
            "has_database_url": has_db_url,
            "error": f"{type(exc).__name__}: {exc}",
        }), 500


# ---------- Public APIs ----------
@app.route("/api/portfolio")
def api_portfolio():
    profile = query_one("SELECT * FROM profile WHERE id = 1") or {}
    projects = query_all("SELECT * FROM projects ORDER BY is_featured DESC, display_order ASC, id DESC")
    skills = query_all("SELECT * FROM skills ORDER BY display_order ASC, id ASC")
    experience = query_all("SELECT * FROM experience ORDER BY display_order ASC, id DESC")
    education = query_all("SELECT * FROM education ORDER BY display_order ASC, id DESC")
    certifications = query_all("SELECT * FROM certifications ORDER BY display_order ASC, id DESC")
    return jsonify({
        "profile": profile,
        "projects": projects,
        "skills": skills,
        "experience": experience,
        "education": education,
        "certifications": certifications,
        "stats": {
            "projects": len(projects),
            "skills": len(skills),
            "certifications": len(certifications),
            "experience": len(experience),
        },
    })


@app.route("/api/projects")
def api_projects():
    category = request.args.get("category", "").strip()
    if category and category.lower() != "all":
        rows = query_all(
            "SELECT * FROM projects WHERE LOWER(category) = LOWER(?) ORDER BY is_featured DESC, display_order ASC, id DESC",
            (category,),
        )
    else:
        rows = query_all("SELECT * FROM projects ORDER BY is_featured DESC, display_order ASC, id DESC")
    return jsonify(rows)


@app.route("/api/skills")
def api_skills():
    return jsonify(query_all("SELECT * FROM skills ORDER BY display_order ASC, id ASC"))


@app.route("/api/experience")
def api_experience():
    return jsonify(query_all("SELECT * FROM experience ORDER BY display_order ASC, id DESC"))


@app.route("/api/education")
def api_education():
    return jsonify(query_all("SELECT * FROM education ORDER BY display_order ASC, id DESC"))


@app.route("/api/certifications")
def api_certifications():
    return jsonify(query_all("SELECT * FROM certifications ORDER BY display_order ASC, id DESC"))


@app.route("/api/contact", methods=["POST"])
def api_contact():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    subject = (data.get("subject") or "Portfolio Inquiry").strip()
    message = (data.get("message") or "").strip()

    if not name or not email or not message:
        return jsonify({"error": "Name, email, and message are required."}), 400
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return jsonify({"error": "Please enter a valid email address."}), 400

    msg_id = execute(
        "INSERT INTO messages (name, email, subject, message) VALUES (?, ?, ?, ?)",
        (name[:120], email[:160], subject[:200], message[:3000]),
    )
    return jsonify({"ok": True, "id": msg_id, "message": "Message sent successfully! I will get back to you soon."})


# ---------- Admin Auth & Pages ----------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "GET":
        if session.get("admin_id"):
            return redirect(url_for("admin_dashboard"))
        return render_template("admin_login.html")

    data = request.get_json(silent=True) or request.form
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    admin = query_one("SELECT * FROM admins WHERE username = ?", (username,))
    if not admin or not check_password_hash(admin["password_hash"], password):
        if request.is_json:
            return jsonify({"error": "Invalid username or password."}), 401
        return render_template("admin_login.html", error="Invalid username or password."), 401

    session["admin_id"] = admin["id"]
    session["admin_user"] = admin["username"]
    if request.is_json:
        return jsonify({"ok": True, "redirect": url_for("admin_dashboard")})
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))


@app.route("/admin")
@login_required
def admin_dashboard():
    return render_template(
        "admin.html",
        admin_user=session.get("admin_user", "admin"),
        db_engine=DB_ENGINE,
    )


# ---------- Admin APIs ----------
@app.route("/api/admin/stats")
@login_required
def admin_stats():
    projects = query_all("SELECT category, is_featured FROM projects")
    skills = query_all("SELECT category FROM skills")
    certs = query_all("SELECT id FROM certifications")
    exps = query_all("SELECT id FROM experience")
    edus = query_all("SELECT id FROM education")
    msgs = query_all("SELECT is_read FROM messages")

    proj_by_cat = {}
    for p in projects:
        proj_by_cat[p["category"]] = proj_by_cat.get(p["category"], 0) + 1

    skill_by_cat = {}
    for s in skills:
        skill_by_cat[s["category"]] = skill_by_cat.get(s["category"], 0) + 1

    unread = sum(1 for m in msgs if not m.get("is_read"))
    return jsonify({
        "counts": {
            "projects": len(projects),
            "featured": sum(1 for p in projects if p.get("is_featured")),
            "skills": len(skills),
            "certifications": len(certs),
            "experience": len(exps),
            "education": len(edus),
            "messages": len(msgs),
            "unread": unread,
        },
        "projects_by_category": proj_by_cat,
        "skills_by_category": skill_by_cat,
        "messages_status": {"Unread": unread, "Read": len(msgs) - unread},
    })


@app.route("/api/admin/profile", methods=["GET", "PUT"])
@login_required
def admin_profile():
    if request.method == "GET":
        return jsonify(query_one("SELECT * FROM profile WHERE id = 1") or {})
    d = request.get_json(silent=True) or {}
    execute(
        """UPDATE profile SET
            full_name=?, tagline=?, availability_text=?, bio=?, email=?, location=?,
            github_url=?, linkedin_url=?, twitter_url=?, kaggle_url=?,
            profile_image=?, resume_url=?
           WHERE id=1""",
        (
            d.get("full_name", "HARSHIT SHARMA"),
            d.get("tagline", ""),
            d.get("availability_text", ""),
            d.get("bio", ""),
            d.get("email", ""),
            d.get("location", ""),
            d.get("github_url", ""),
            d.get("linkedin_url", ""),
            d.get("twitter_url", ""),
            d.get("kaggle_url", ""),
            d.get("profile_image", "/static/img/profile.svg"),
            d.get("resume_url", ""),
        ),
    )
    return jsonify({"ok": True})


@app.route("/api/admin/upload", methods=["POST"])
@login_required
def admin_upload():
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify({"error": "No file selected."}), 400
    if not allowed_file(file.filename):
        return jsonify({"error": "Unsupported file type. Allowed: png, jpg, jpeg, webp, gif, svg, pdf."}), 400
    ext = file.filename.rsplit(".", 1)[1].lower()
    safe_base = secure_filename(file.filename.rsplit(".", 1)[0])[:40] or "asset"
    unique_name = f"{safe_base}_{uuid.uuid4().hex[:8]}.{ext}"

    if SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY:
        try:
            content_type = file.mimetype or mimetypes.guess_type(unique_name)[0] or "application/octet-stream"
            public_url = _upload_to_supabase_storage(file.read(), unique_name, content_type)
            if public_url:
                return jsonify({"ok": True, "url": public_url, "filename": unique_name, "storage": "supabase"})
        except (urllib.error.URLError, RuntimeError) as exc:
            return jsonify({"error": f"Supabase Storage upload failed: {exc}"}), 502

    file.save(os.path.join(UPLOAD_DIR, unique_name))
    return jsonify({"ok": True, "url": f"/static/uploads/{unique_name}", "filename": unique_name, "storage": "local"})


RESOURCE_CONFIG = {
    "projects": {
        "fields": [
            "title", "description", "category", "tech_stack",
            "thumbnail_url", "github_url", "live_url", "is_featured", "display_order",
        ],
        "order": "is_featured DESC, display_order ASC, id DESC",
        "required": ["title", "description", "category"],
    },
    "skills": {
        "fields": ["name", "category", "icon", "display_order"],
        "order": "display_order ASC, id ASC",
        "required": ["name", "category"],
    },
    "experience": {
        "fields": ["role", "company", "location", "period", "description", "highlights", "display_order"],
        "order": "display_order ASC, id DESC",
        "required": ["role", "company", "period"],
    },
    "education": {
        "fields": ["degree", "institution", "location", "period", "description", "display_order"],
        "order": "display_order ASC, id DESC",
        "required": ["degree", "institution", "period"],
    },
    "certifications": {
        "fields": [
            "title", "issuer", "issue_date", "credential_id",
            "credential_url", "image_url", "description", "display_order",
        ],
        "order": "display_order ASC, id DESC",
        "required": ["title", "issuer"],
    },
}


@app.route("/api/admin/<resource>", methods=["GET", "POST"])
@login_required
def admin_resource_list(resource):
    cfg = RESOURCE_CONFIG.get(resource)
    if not cfg:
        return jsonify({"error": "Not found"}), 404
    if request.method == "GET":
        return jsonify(query_all(f"SELECT * FROM {resource} ORDER BY {cfg['order']}"))

    d = request.get_json(silent=True) or {}
    for req in cfg["required"]:
        if not str(d.get(req, "")).strip():
            return jsonify({"error": f"Field '{req}' is required."}), 400
    cols = cfg["fields"]
    vals = []
    for c in cols:
        if c == "is_featured":
            vals.append(to_bool(d.get(c, 0)))
        elif c == "display_order":
            vals.append(int(d.get(c) or 0))
        else:
            vals.append(str(d.get(c) or "").strip())
    placeholders = ",".join(["?"] * len(cols))
    new_id = execute(f"INSERT INTO {resource} ({','.join(cols)}) VALUES ({placeholders})", tuple(vals))
    return jsonify({"ok": True, "id": new_id}), 201


@app.route("/api/admin/<resource>/<int:item_id>", methods=["PUT", "DELETE"])
@login_required
def admin_resource_item(resource, item_id):
    cfg = RESOURCE_CONFIG.get(resource)
    if not cfg:
        return jsonify({"error": "Not found"}), 404
    if request.method == "DELETE":
        execute(f"DELETE FROM {resource} WHERE id = ?", (item_id,))
        return jsonify({"ok": True})

    d = request.get_json(silent=True) or {}
    cols = cfg["fields"]
    vals = []
    for c in cols:
        if c == "is_featured":
            vals.append(to_bool(d.get(c, 0)))
        elif c == "display_order":
            vals.append(int(d.get(c) or 0))
        else:
            vals.append(str(d.get(c) or "").strip())
    set_clause = ",".join([f"{c}=?" for c in cols])
    execute(f"UPDATE {resource} SET {set_clause} WHERE id = ?", tuple(vals) + (item_id,))
    return jsonify({"ok": True})


@app.route("/api/admin/messages")
@login_required
def admin_messages():
    return jsonify(query_all("SELECT * FROM messages ORDER BY created_at DESC, id DESC"))


@app.route("/api/admin/messages/<int:msg_id>/read", methods=["PUT"])
@login_required
def admin_message_read(msg_id):
    d = request.get_json(silent=True) or {}
    execute("UPDATE messages SET is_read = ? WHERE id = ?", (to_bool(d.get("is_read", True)), msg_id))
    return jsonify({"ok": True})


@app.route("/api/admin/messages/<int:msg_id>", methods=["DELETE"])
@login_required
def admin_message_delete(msg_id):
    execute("DELETE FROM messages WHERE id = ?", (msg_id,))
    return jsonify({"ok": True})


@app.route("/api/admin/change-password", methods=["POST"])
@login_required
def admin_change_password():
    d = request.get_json(silent=True) or {}
    current_pw = d.get("current_password") or ""
    new_pw = d.get("new_password") or ""
    confirm_pw = d.get("confirm_password") or ""

    if not current_pw or not new_pw:
        return jsonify({"error": "Current and new passwords are required."}), 400
    if len(new_pw) < 6:
        return jsonify({"error": "New password must be at least 6 characters."}), 400
    if confirm_pw and new_pw != confirm_pw:
        return jsonify({"error": "New passwords do not match."}), 400

    admin = query_one("SELECT * FROM admins WHERE id = ?", (session["admin_id"],))
    if not admin or not check_password_hash(admin["password_hash"], current_pw):
        return jsonify({"error": "Current password is incorrect."}), 400

    execute(
        "UPDATE admins SET password_hash = ? WHERE id = ?",
        (generate_password_hash(new_pw), session["admin_id"]),
    )
    return jsonify({"ok": True, "message": "Password updated successfully!"})


@app.after_request
def apply_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    elif request.path.startswith("/static/css/") or request.path.startswith("/static/js/") or request.path.startswith("/static/img/"):
        response.headers["Cache-Control"] = "public, max-age=604800, stale-while-revalidate=86400"
    return response


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=int(os.environ.get("PORT", "5000")))
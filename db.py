import os
import sqlite3
from werkzeug.security import generate_password_hash


def _load_local_env():
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
                val = val[1:-1]
            os.environ.setdefault(key, val)


_load_local_env()

DATABASE_URL = (
    os.environ.get("DATABASE_URL")
    or os.environ.get("POSTGRES_URL")
    or os.environ.get("SUPABASE_DB_URL")
    or ""
).strip()

USE_POSTGRES = False
USE_MYSQL = False

if DATABASE_URL:
    try:
        import psycopg2  # noqa: F401
        import psycopg2.extras  # noqa: F401
        USE_POSTGRES = True
    except ImportError:
        USE_POSTGRES = False

MYSQL_HOST = os.environ.get("MYSQL_HOST", "").strip()
if not USE_POSTGRES and MYSQL_HOST:
    try:
        import pymysql  # noqa: F401
        USE_MYSQL = True
    except ImportError:
        USE_MYSQL = False

if USE_POSTGRES:
    DB_ENGINE = "Supabase PostgreSQL"
elif USE_MYSQL:
    DB_ENGINE = "MySQL"
else:
    DB_ENGINE = "SQLite"

_DEFAULT_SQLITE_DIR = "/tmp" if os.environ.get("VERCEL") else os.path.dirname(os.path.abspath(__file__))
SQLITE_PATH = os.environ.get("SQLITE_PATH", os.path.join(_DEFAULT_SQLITE_DIR, "portfolio.db"))


_VALID_LIBPQ_PARAMS = {
    "sslmode", "sslcert", "sslkey", "sslrootcert", "sslcrl",
    "connect_timeout", "application_name", "options", "channel_binding",
    "keepalives", "keepalives_idle", "keepalives_interval", "keepalives_count",
}


def _normalize_pg_url(url: str) -> str:
    from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]

    parts = urlsplit(url)
    # Strip non-libpq query params injected by Vercel/Supabase/Prisma (e.g. supa, pgbouncer)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k.lower() in _VALID_LIBPQ_PARAMS]
    has_ssl = any(k.lower() == "sslmode" for k, _ in query)
    if not has_ssl and ("supabase.co" in parts.netloc or "supabase.com" in parts.netloc or os.environ.get("VERCEL")):
        query.append(("sslmode", "require"))

    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def get_connection():
    if USE_POSTGRES:
        import psycopg2
        import psycopg2.extras
        conn = psycopg2.connect(
            _normalize_pg_url(DATABASE_URL),
            cursor_factory=psycopg2.extras.RealDictCursor,
            connect_timeout=10,
        )
        conn.autocommit = True
        return conn

    if USE_MYSQL:
        import pymysql
        return pymysql.connect(
            host=MYSQL_HOST,
            port=int(os.environ.get("MYSQL_PORT", "3306")),
            user=os.environ.get("MYSQL_USER", "root"),
            password=os.environ.get("MYSQL_PASSWORD", ""),
            database=os.environ.get("MYSQL_DATABASE", "portfolio_db"),
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True,
        )

    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _adapt_sql(sql: str) -> str:
    if USE_POSTGRES or USE_MYSQL:
        return sql.replace("?", "%s")
    return sql


def _normalize_row(row):
    if row is None:
        return None
    d = dict(row)
    # Keep created_at JSON-serializable across engines
    if "created_at" in d and d["created_at"] is not None and not isinstance(d["created_at"], str):
        d["created_at"] = d["created_at"].isoformat()
    return d


def query_all(sql: str, params=()):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(_adapt_sql(sql), params)
        return [_normalize_row(r) for r in cur.fetchall()]
    finally:
        conn.close()


def query_one(sql: str, params=()):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(_adapt_sql(sql), params)
        return _normalize_row(cur.fetchone())
    finally:
        conn.close()


def execute(sql: str, params=()):
    conn = get_connection()
    try:
        cur = conn.cursor()
        adapted = _adapt_sql(sql)
        is_insert = adapted.lstrip().upper().startswith("INSERT ")
        if USE_POSTGRES and is_insert and "RETURNING" not in adapted.upper():
            adapted = adapted.rstrip().rstrip(";") + " RETURNING id"
            cur.execute(adapted, params)
            row = cur.fetchone()
            return row["id"] if row else None
        cur.execute(adapted, params)
        if not (USE_POSTGRES or USE_MYSQL):
            conn.commit()
        return getattr(cur, "lastrowid", None)
    finally:
        conn.close()


def to_bool(val):
    """Convert truthy form/JSON value to engine-appropriate boolean/int."""
    b = bool(int(val)) if str(val).isdigit() else str(val).lower() in ("true", "1", "yes", "on") if isinstance(val, str) else bool(val)
    return b if USE_POSTGRES else (1 if b else 0)


def init_db():
    if USE_POSTGRES:
        schema_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "supabase_schema.sql")
        conn = get_connection()
        try:
            cur = conn.cursor()
            # Fast check: skip heavy DDL on warm/initialized Supabase cold starts
            cur.execute("SELECT to_regclass('public.profile') AS tbl")
            exists = (cur.fetchone() or {}).get("tbl")
            if not exists and os.path.exists(schema_path):
                with open(schema_path, "r", encoding="utf-8") as f:
                    cur.execute(f.read())
        finally:
            conn.close()

    elif USE_MYSQL:
        import pymysql
        db_name = os.environ.get("MYSQL_DATABASE", "portfolio_db")
        boot = pymysql.connect(
            host=MYSQL_HOST,
            port=int(os.environ.get("MYSQL_PORT", "3306")),
            user=os.environ.get("MYSQL_USER", "root"),
            password=os.environ.get("MYSQL_PASSWORD", ""),
            autocommit=True,
        )
        try:
            boot.cursor().execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        finally:
            boot.close()
        schema_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")
        conn = get_connection()
        try:
            with open(schema_path, "r", encoding="utf-8") as f:
                statements = [s.strip() for s in f.read().split(";") if s.strip()]
            cur = conn.cursor()
            for stmt in statements:
                upper = stmt.upper()
                if upper.startswith("CREATE DATABASE") or upper.startswith("USE "):
                    continue
                cur.execute(stmt)
        finally:
            conn.close()

    else:
        conn = get_connection()
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS admins (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS profile (
                    id INTEGER PRIMARY KEY,
                    full_name TEXT NOT NULL,
                    tagline TEXT NOT NULL,
                    availability_text TEXT DEFAULT 'Open to AI/ML & Data Science Roles',
                    bio TEXT,
                    email TEXT,
                    location TEXT,
                    github_url TEXT,
                    linkedin_url TEXT,
                    twitter_url TEXT,
                    kaggle_url TEXT,
                    profile_image TEXT,
                    resume_url TEXT
                );
                CREATE TABLE IF NOT EXISTS skills (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    icon TEXT DEFAULT 'bi-code-slash',
                    display_order INTEGER DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    category TEXT NOT NULL,
                    tech_stack TEXT,
                    thumbnail_url TEXT,
                    github_url TEXT,
                    live_url TEXT,
                    is_featured INTEGER DEFAULT 0,
                    display_order INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS experience (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    company TEXT NOT NULL,
                    location TEXT,
                    period TEXT NOT NULL,
                    description TEXT,
                    highlights TEXT,
                    display_order INTEGER DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS education (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    degree TEXT NOT NULL,
                    institution TEXT NOT NULL,
                    location TEXT,
                    period TEXT NOT NULL,
                    description TEXT,
                    display_order INTEGER DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS certifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    issuer TEXT NOT NULL,
                    issue_date TEXT,
                    credential_id TEXT,
                    credential_url TEXT,
                    image_url TEXT,
                    description TEXT,
                    display_order INTEGER DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    subject TEXT,
                    message TEXT NOT NULL,
                    is_read INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            conn.commit()
        finally:
            conn.close()

    _seed_if_empty()


def _seed_if_empty():
    admin_user = os.environ.get("ADMIN_USERNAME", "admin")
    admin_pass = os.environ.get("ADMIN_PASSWORD", "admin123")
    if not query_one("SELECT id FROM admins LIMIT 1"):
        execute(
            "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
            (admin_user, generate_password_hash(admin_pass)),
        )

    if not query_one("SELECT id FROM profile WHERE id = 1"):
        execute(
            """
            INSERT INTO profile
            (id, full_name, tagline, availability_text, bio, email, location,
             github_url, linkedin_url, twitter_url, kaggle_url, profile_image, resume_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                1,
                "HARSHIT SHARMA",
                "Associate – Data Science | AI/ML | Data Analytics",
                "Seeking Associate / Sr. Associate Data Science & AI/ML Roles",
                "B.Tech Computer Science & Engineering student with practical Data Science training and internship "
                "experience at Pedestal Techno World. Hands-on in Python, SQL, Pandas, NumPy, statistics, EDA, "
                "machine learning and Streamlit. Built practical ML and automation projects and seeking an "
                "Associate/Sr. Associate opportunity to solve real-world business problems using data.",
                "Harshitsharmaeng89@gmail.com",
                "Rajasthan, India · +91 8955806549",
                "https://github.com/harshit8955",
                "https://www.linkedin.com/in/harshit-sharma-5851352b2",
                "",
                "",
                "/static/img/profile.svg",
                "",
            ),
        )

    if not query_one("SELECT id FROM skills LIMIT 1"):
        skills = [
            # Programming
            ("Python", "Programming", "bi-filetype-py", 1),
            ("SQL", "Programming", "bi-database", 2),
            # Data Science
            ("Pandas", "Data Science", "bi-table", 3),
            ("NumPy", "Data Science", "bi-grid-3x3", 4),
            ("Data Cleaning", "Data Science", "bi-funnel", 5),
            ("EDA", "Data Science", "bi-search", 6),
            ("Feature Engineering", "Data Science", "bi-tools", 7),
            # Machine Learning
            ("Regression", "Machine Learning", "bi-graph-up", 8),
            ("Classification", "Machine Learning", "bi-diagram-2", 9),
            ("KNN", "Machine Learning", "bi-bounding-box", 10),
            ("Decision Tree", "Machine Learning", "bi-diagram-3", 11),
            ("Random Forest", "Machine Learning", "bi-layers", 12),
            ("Clustering", "Machine Learning", "bi-circle", 13),
            ("Model Evaluation", "Machine Learning", "bi-speedometer2", 14),
            # Statistics
            ("Probability", "Statistics", "bi-percent", 15),
            ("Distributions", "Statistics", "bi-bar-chart-steps", 16),
            ("Correlation", "Statistics", "bi-bezier2", 17),
            ("Hypothesis Testing", "Statistics", "bi-check2-circle", 18),
            # Data Visualization
            ("Matplotlib", "Data Visualization", "bi-bar-chart", 19),
            ("Seaborn", "Data Visualization", "bi-pie-chart", 20),
            ("Streamlit", "Data Visualization", "bi-window-stack", 21),
            ("Jupyter Notebook", "Data Visualization", "bi-journal-code", 22),
            # Databases and Tools
            ("MySQL", "Databases and Tools", "bi-database-fill", 23),
            ("Git", "Databases and Tools", "bi-git", 24),
            ("GitHub", "Databases and Tools", "bi-github", 25),
            ("VS Code", "Databases and Tools", "bi-code-square", 26),
        ]
        for s in skills:
            execute(
                "INSERT INTO skills (name, category, icon, display_order) VALUES (?, ?, ?, ?)",
                s,
            )

    if not query_one("SELECT id FROM projects LIMIT 1"):
        projects = [
            (
                "Customer Churn Prediction",
                "Developed an end-to-end workflow for customer churn prediction with data cleaning, EDA, "
                "feature preparation and classification. Compared models using appropriate evaluation metrics.",
                "Machine Learning",
                "Python,Pandas,Scikit-learn",
                "",
                "https://github.com/harshit8955",
                "",
                to_bool(1),
                1,
            ),
            (
                "Banking Management System",
                "Developed an interactive banking application with customer/account operations and transaction "
                "handling. Designed a Streamlit interface with database-driven functionality.",
                "Web Development",
                "Python,Streamlit,MySQL",
                "",
                "https://github.com/harshit8955",
                "",
                to_bool(1),
                2,
            ),
            (
                "Image Analysis & Processing",
                "Built an image-analysis workflow covering image loading, preprocessing and basic "
                "image-processing techniques.",
                "Data Science",
                "Python,PIL",
                "",
                "https://github.com/harshit8955",
                "",
                to_bool(0),
                3,
            ),
            (
                "Python Email Automation Toolkit",
                "Built utilities for sending emails with attachments, fetching/reading emails, "
                "searching/filtering messages and downloading attachments.",
                "Python",
                "Python",
                "",
                "https://github.com/harshit8955",
                "",
                to_bool(0),
                4,
            ),
        ]
        for p in projects:
            execute(
                """INSERT INTO projects
                (title, description, category, tech_stack, thumbnail_url, github_url, live_url, is_featured, display_order)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                p,
            )

    if not query_one("SELECT id FROM experience LIMIT 1"):
        execute(
            """INSERT INTO experience
            (role, company, location, period, description, highlights, display_order)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                "Data Science Intern / Trainee",
                "Pedestal Techno World Pvt. Limited",
                "India",
                "Jun 2026 – Sep 2026",
                "Practical Data Science training and internship focused on data preprocessing, statistics, "
                "machine learning, and analytical apps.",
                "Worked on data preprocessing, exploratory data analysis, statistics and machine learning tasks.|"
                "Built and evaluated Scikit-learn models using suitable performance metrics.|"
                "Developed analytical solutions and presented insights through visualizations and Streamlit applications.",
                1,
            ),
        )

    if not query_one("SELECT id FROM education LIMIT 1"):
        execute(
            """INSERT INTO education
            (degree, institution, location, period, description, display_order)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (
                "B.Tech – Computer Science and Engineering",
                "Bikaner Technical University (BTU)",
                "Bikaner, Rajasthan",
                "Pursuing",
                "Core Strengths: Analytical Thinking, Problem Solving, Data-Driven Decision Making, "
                "Continuous Learning, Team Collaboration.",
                1,
            ),
        )

    if not query_one("SELECT id FROM certifications LIMIT 1"):
        certs = [
            (
                "Data Science Training + Internship",
                "Pedestal Techno World Pvt. Limited",
                "Sep 2026",
                "",
                "",
                "",
                "Completed practical Data Science training and internship covering data preprocessing, "
                "EDA, statistics, Scikit-learn, and Streamlit.",
                1,
            ),
            (
                "Python (Basic) Certificate",
                "HackerRank",
                "Verified",
                "",
                "https://www.hackerrank.com/",
                "",
                "Certified foundational skills in Python programming, data structures, and problem solving.",
                2,
            ),
        ]
        for c in certs:
            execute(
                """INSERT INTO certifications
                (title, issuer, issue_date, credential_id, credential_url, image_url, description, display_order)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                c,
            )
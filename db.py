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
USE_MYSQL = False
MYSQL_HOST = os.environ.get("MYSQL_HOST", "").strip()
if MYSQL_HOST:
    try:
        import pymysql  # noqa: F401
        USE_MYSQL = True
    except ImportError:
        USE_MYSQL = False

_DEFAULT_SQLITE_DIR = "/tmp" if os.environ.get("VERCEL") else os.path.dirname(os.path.abspath(__file__))
SQLITE_PATH = os.environ.get("SQLITE_PATH", os.path.join(_DEFAULT_SQLITE_DIR, "portfolio.db"))


def get_connection():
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
    return sql.replace("?", "%s") if USE_MYSQL else sql


def query_all(sql: str, params=()):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(_adapt_sql(sql), params)
        rows = cur.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def query_one(sql: str, params=()):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(_adapt_sql(sql), params)
        row = cur.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def execute(sql: str, params=()):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(_adapt_sql(sql), params)
        if not USE_MYSQL:
            conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def init_db():
    if USE_MYSQL:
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
                "I design intelligent systems, transform complex datasets into actionable insights, "
                "and build production-ready Python & machine learning applications that solve real-world problems.",
                "Harshitsharmaeng89@gmail.com",
                "India",
                "https://github.com/harshit8955",
                "https://www.linkedin.com/in/harshit-sharma-5851352b2",
                "https://x.com/harshitsharma",
                "https://kaggle.com/harshitsharma",
                "/static/img/profile.svg",
                "",
            ),
        )

    if not query_one("SELECT id FROM skills LIMIT 1"):
        skills = [
            # Programming
            ("Python", "Programming", "bi-filetype-py", 1),
            ("SQL", "Programming", "bi-database", 2),
            ("JavaScript", "Programming", "bi-filetype-js", 3),
            ("C++", "Programming", "bi-code-square", 4),
            # Data Science
            ("Pandas", "Data Science", "bi-table", 5),
            ("NumPy", "Data Science", "bi-grid-3x3", 6),
            ("EDA & Feature Eng.", "Data Science", "bi-search", 7),
            ("Data Cleaning", "Data Science", "bi-funnel", 8),
            # Machine Learning
            ("Scikit-learn", "Machine Learning", "bi-cpu", 9),
            ("TensorFlow", "Machine Learning", "bi-diagram-3", 10),
            ("PyTorch", "Machine Learning", "bi-lightning-charge", 11),
            ("NLP & LLMs", "Machine Learning", "bi-chat-square-text", 12),
            ("XGBoost", "Machine Learning", "bi-layers", 13),
            # Statistics
            ("Probability", "Statistics", "bi-percent", 14),
            ("Hypothesis Testing", "Statistics", "bi-check2-circle", 15),
            ("Regression Analysis", "Statistics", "bi-graph-up-arrow", 16),
            ("A/B Testing", "Statistics", "bi-sliders", 17),
            # Data Visualization
            ("Matplotlib", "Data Visualization", "bi-bar-chart", 18),
            ("Seaborn", "Data Visualization", "bi-pie-chart", 19),
            ("Plotly", "Data Visualization", "bi-activity", 20),
            ("Power BI", "Data Visualization", "bi-bar-chart-line", 21),
            # Web Development
            ("Flask", "Web Development", "bi-hdd-network", 22),
            ("FastAPI", "Web Development", "bi-rocket-takeoff", 23),
            ("HTML5 & CSS3", "Web Development", "bi-filetype-html", 24),
            ("Bootstrap 5", "Web Development", "bi-bootstrap", 25),
            # Databases and Tools
            ("MySQL", "Databases and Tools", "bi-database-fill", 26),
            ("PostgreSQL", "Databases and Tools", "bi-server", 27),
            ("Git & GitHub", "Databases and Tools", "bi-git", 28),
            ("Docker", "Databases and Tools", "bi-box-seam", 29),
            ("Jupyter Notebook", "Databases and Tools", "bi-journal-code", 30),
        ]
        for s in skills:
            execute(
                "INSERT INTO skills (name, category, icon, display_order) VALUES (?, ?, ?, ?)",
                s,
            )

    if not query_one("SELECT id FROM projects LIMIT 1"):
        projects = [
            (
                "AI Document Intelligence & RAG Assistant",
                "End-to-end Retrieval-Augmented Generation pipeline that ingests PDFs, builds semantic embeddings, and answers domain queries with source citations via a clean Flask web interface.",
                "AI",
                "Python,LangChain,FAISS,Flask,OpenAI API",
                "",
                "https://github.com/harshit8955",
                "https://github.com/harshit8955",
                1,
                1,
            ),
            (
                "Customer Churn Prediction Engine",
                "Production-ready machine learning workflow comparing Random Forest, XGBoost, and Logistic Regression with SHAP explainability and an interactive risk dashboard.",
                "Machine Learning",
                "Python,Scikit-learn,XGBoost,SHAP,Plotly",
                "",
                "https://github.com/harshit8955",
                "https://github.com/harshit8955",
                1,
                2,
            ),
            (
                "Retail Sales Forecasting & Analytics Suite",
                "Time-series forecasting system analyzing seasonality, store-level trends, and inventory demand using Pandas, Prophet, and dynamic visual reports.",
                "Data Science",
                "Python,Pandas,Prophet,Matplotlib,MySQL",
                "",
                "https://github.com/harshit8955",
                "",
                0,
                3,
            ),
            (
                "Automated Resume Screener (NLP)",
                "Semantic matching tool that parses resumes, extracts key competencies, and ranks candidate-role alignment using TF-IDF and transformer embeddings.",
                "AI",
                "Python,spaCy,Transformers,Flask,SQL",
                "",
                "https://github.com/harshit8955",
                "",
                0,
                4,
            ),
            (
                "ETL Data Quality Pipeline CLI",
                "Modular Python CLI tool for automated CSV/SQL ingestion, schema validation, anomaly flagging, and structured audit logging.",
                "Python",
                "Python,Pandas,SQLAlchemy,Pytest",
                "",
                "https://github.com/harshit8955",
                "",
                0,
                5,
            ),
            (
                "Portfolio CMS & Analytics Platform",
                "Full-stack Flask web application powering this AI Futuristic Bento Grid portfolio with a dark-mode admin dashboard, REST APIs, and Chart.js insights.",
                "Web Development",
                "Python,Flask,MySQL,Bootstrap 5,Chart.js",
                "",
                "https://github.com/harshit8955",
                "",
                0,
                6,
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
        exps = [
            (
                "Data Science & AI/ML Developer",
                "Freelance & Research Projects",
                "Remote / India",
                "2024 – Present",
                "Building machine learning pipelines, predictive models, and Flask-backed AI web applications for analytics and automation.",
                "Engineered end-to-end RAG and NLP workflows|Built interactive KPI dashboards using Python, Plotly, and MySQL|Deployed REST APIs for model inference and reporting",
                1,
            ),
            (
                "Python & Data Analytics Intern",
                "Analytics Solutions Lab",
                "India",
                "2023 – 2024",
                "Collaborated on exploratory data analysis, SQL reporting automation, and supervised modeling prototypes.",
                "Automated recurring ETL scripts in Python and Pandas|Improved reporting turnaround through clean SQL views|Presented visual insights to stakeholders",
                2,
            ),
        ]
        for e in exps:
            execute(
                """INSERT INTO experience
                (role, company, location, period, description, highlights, display_order)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                e,
            )

    if not query_one("SELECT id FROM education LIMIT 1"):
        edus = [
            (
                "Bachelor of Technology / Computer Science & Data Science",
                "University Institute of Technology",
                "India",
                "2021 – 2025",
                "Focused on Algorithms, Database Management Systems, Statistics, Machine Learning, and Artificial Intelligence.",
                1,
            ),
            (
                "Higher Secondary Education (PCM & CS)",
                "Senior Secondary Public School",
                "India",
                "2019 – 2021",
                "Strong foundation in Mathematics, Physics, and Computer Science.",
                2,
            ),
        ]
        for ed in edus:
            execute(
                """INSERT INTO education
                (degree, institution, location, period, description, display_order)
                VALUES (?, ?, ?, ?, ?, ?)""",
                ed,
            )

    if not query_one("SELECT id FROM certifications LIMIT 1"):
        certs = [
            (
                "Machine Learning Specialization",
                "DeepLearning.AI / Stanford Online",
                "2024",
                "DL-ML-2024",
                "https://www.coursera.org/",
                "",
                "Supervised learning, neural networks, decision trees, clustering, and recommender systems.",
                1,
            ),
            (
                "IBM Data Science Professional Certificate",
                "IBM",
                "2024",
                "IBM-DS-2024",
                "https://www.coursera.org/",
                "",
                "Python, SQL, data analysis, visualization, machine learning, and capstone analytics project.",
                2,
            ),
            (
                "SQL & Relational Database Design",
                "HackerRank / Online Credential",
                "2023",
                "SQL-HR-2023",
                "https://www.hackerrank.com/",
                "",
                "Complex joins, window functions, indexing, and query optimization in MySQL.",
                3,
            ),
            (
                "Python for Data Science & AI",
                "Cognitive Class",
                "2023",
                "PY-DS-2023",
                "https://cognitiveclass.ai/",
                "",
                "Core Python programming, Pandas, NumPy, REST APIs, and Jupyter workflows.",
                4,
            ),
        ]
        for c in certs:
            execute(
                """INSERT INTO certifications
                (title, issuer, issue_date, credential_id, credential_url, image_url, description, display_order)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                c,
            )


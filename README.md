# Flask Portfolio

A production-minded, responsive portfolio site with a MySQL-ready SQLAlchemy data layer and a SQLite fallback for local development and tests.

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
flask --app manage.py setup
flask --app manage.py run --debug
```

Set `DATABASE_URL` to `mysql+pymysql://user:password@host/database` for MySQL. The setup command creates all tables and the first administrator. Change the credentials in `.env` before deployment.

## Features

Public portfolio, project filtering, theme toggle, contact and moderated feedback forms, admin authentication, CSRF protection, CRUD for portfolio content, secure extension-checked uploads, optional SMTP notifications, robots/sitemap endpoints, migrations support, and focused pytest coverage.

For schema migrations use `flask --app manage.py db init`, then `db migrate` and `db upgrade`.

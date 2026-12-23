# Harshit Sharma — AI Futuristic Bento Grid Portfolio

Personal portfolio and private CMS admin dashboard built with **Python Flask**, **Bootstrap 5**, **Vanilla JS**, **Chart.js**, and **SQLite** (with optional **MySQL** support).

- **GitHub:** https://github.com/harshit8955
- **Role:** Data Scientist | AI/ML Developer | Python Developer

## Features
- AI Futuristic dark/light theme (`#080B16` / Electric Blue / Neon Purple / Cyan) with glassmorphism & `prefers-reduced-motion`
- Hero section with animated typing effect, glowing portrait frame, and floating tech badges (`Python`, `AI`, `ML`, `SQL`)
- Asymmetric Bento Grid overview (About, Skills, Featured Projects, Experience, Education, Certifications, GitHub, Contact)
- Categorized Skills (no invented proficiency percentages)
- Dynamic Project Showcase with category filtering (`All`, `Python`, `Data Science`, `Machine Learning`, `AI`, `Web Development`)
- Glowing vertical Experience & Education timelines
- Certifications gallery with modal viewer
- Contact Bento form backed by Flask REST API
- Private authenticated Admin Dashboard (`/admin`) with Chart.js analytics, searchable CRUD, profile editor, and file uploads

## Local Setup
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
- Portfolio: `http://127.0.0.1:5000`
- Admin Dashboard: `http://127.0.0.1:5000/admin` (default: `admin` / `admin123` — override via `ADMIN_USERNAME` and `ADMIN_PASSWORD` env vars)

## Environment Variables
Copy `.env.example` to `.env`:
- `SECRET_KEY` — Strong random secret for Flask sessions
- `ADMIN_USERNAME` / `ADMIN_PASSWORD` — Admin dashboard login
- `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE` — Optional; leave `MYSQL_HOST` blank to use SQLite (`portfolio.db`)

## Push to GitHub
```bash
git init
git add .
git commit -m "Initial portfolio commit"
git branch -M main
git remote add origin https://github.com/harshit8955/Portfolio.git
git push -u origin main
```

## Deploy (Render / Railway)
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn app:app`
- Set `SECRET_KEY`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD` in your host's environment variables.

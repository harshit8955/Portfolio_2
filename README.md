# Harshit Sharma — AI Futuristic Bento Grid Portfolio

Personal portfolio and private CMS admin dashboard built with **Python Flask**, **Bootstrap 5**, **Vanilla JS**, **Chart.js**, **Supabase PostgreSQL**, and **Vercel** (with **MySQL** and local **SQLite** fallback).

- **GitHub:** https://github.com/harshit8955/Portfolio_2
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
- Private authenticated Admin Dashboard (`/admin`) with Chart.js analytics, searchable CRUD, profile editor, and file uploads (Supabase Storage supported)
- Security & caching headers, SEO/Open Graph meta tags, `/api/health` endpoint, and GitHub Actions CI

## Local Setup
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
- Portfolio: `http://127.0.0.1:5000`
- Admin Dashboard: `http://127.0.0.1:5000/admin` (override defaults via `ADMIN_USERNAME` and `ADMIN_PASSWORD`)

## Deploy with GitHub + Supabase + Vercel

### 1. Supabase Database (PostgreSQL)
1. Create a Supabase project (recommended region: `ap-south-1` Mumbai).
2. Run [`supabase_schema.sql`](supabase_schema.sql) in **SQL Editor** (creates all tables, performance indexes, and enables Row-Level Security on every table).
3. Copy your **Transaction Pooler** connection string (`port 6543`) from **Connect → Connection string**.
4. *(Optional, for persistent uploads on Vercel)* Create a public Storage bucket named `portfolio-assets` and copy `SUPABASE_URL` + `SUPABASE_SERVICE_ROLE_KEY`.

### 2. GitHub
Push changes to `main`:
```bash
git add .
git commit -m "Make portfolio deployment-ready for Vercel + Supabase"
git push origin main
```
GitHub Actions (`.github/workflows/ci.yml`) automatically validates `vercel.json`, Python syntax, and smoke-tests all Flask endpoints.

### 3. Vercel
1. Import `harshit8955/Portfolio_2` in **Vercel → Add New Project**.
2. Set these **Environment Variables** in **Project Settings → Environment Variables**:
   - `SECRET_KEY` — strong random string
   - `ADMIN_USERNAME` — your admin username
   - `ADMIN_PASSWORD` — strong admin password
   - `DATABASE_URL` — Supabase Transaction Pooler URI (`?sslmode=require`)
   - `SUPABASE_URL` *(optional)* — project URL for persistent uploads
   - `SUPABASE_SERVICE_ROLE_KEY` *(optional)* — service role key for Storage uploads (server-side only, never exposed to client)
   - `SUPABASE_BUCKET` *(optional)* — `portfolio-assets`
3. Deploy — Vercel automatically builds `api/index.py` with `vercel.json` rewrites and cache/security headers.
4. Verify `https://<your-domain>/api/health` returns `{"ok": true, "database": "Supabase PostgreSQL"}`.
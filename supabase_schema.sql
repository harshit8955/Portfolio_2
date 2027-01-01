-- =========================================================
-- Harshit Sharma Portfolio — Supabase (PostgreSQL) Schema
-- Run in Supabase SQL Editor or via MCP execute_sql
-- =========================================================

-- Admins table (private: backend-only via Postgres / service role)
CREATE TABLE IF NOT EXISTS public.admins (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Public profile singleton (id = 1)
CREATE TABLE IF NOT EXISTS public.profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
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

-- Skills catalog
CREATE TABLE IF NOT EXISTS public.skills (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    icon TEXT DEFAULT 'bi-code-slash',
    display_order INTEGER NOT NULL DEFAULT 0
);

-- Projects showcase
CREATE TABLE IF NOT EXISTS public.projects (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    tech_stack TEXT,
    thumbnail_url TEXT,
    github_url TEXT,
    live_url TEXT,
    is_featured BOOLEAN NOT NULL DEFAULT FALSE,
    display_order INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Professional experience timeline
CREATE TABLE IF NOT EXISTS public.experience (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    role TEXT NOT NULL,
    company TEXT NOT NULL,
    location TEXT,
    period TEXT NOT NULL,
    description TEXT,
    highlights TEXT,
    display_order INTEGER NOT NULL DEFAULT 0
);

-- Education timeline
CREATE TABLE IF NOT EXISTS public.education (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    degree TEXT NOT NULL,
    institution TEXT NOT NULL,
    location TEXT,
    period TEXT NOT NULL,
    description TEXT,
    display_order INTEGER NOT NULL DEFAULT 0
);

-- Certifications gallery
CREATE TABLE IF NOT EXISTS public.certifications (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title TEXT NOT NULL,
    issuer TEXT NOT NULL,
    issue_date TEXT,
    credential_id TEXT,
    credential_url TEXT,
    image_url TEXT,
    description TEXT,
    display_order INTEGER NOT NULL DEFAULT 0
);

-- Contact form messages (private: backend-only via Postgres / service role)
CREATE TABLE IF NOT EXISTS public.messages (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    subject TEXT,
    message TEXT NOT NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Performance indexes matching Flask query ORDER BY / WHERE clauses
CREATE INDEX IF NOT EXISTS idx_projects_featured_order
    ON public.projects (is_featured DESC, display_order ASC, id DESC);
CREATE INDEX IF NOT EXISTS idx_projects_category_lower
    ON public.projects (LOWER(category));
CREATE INDEX IF NOT EXISTS idx_skills_order
    ON public.skills (display_order ASC, id ASC);
CREATE INDEX IF NOT EXISTS idx_experience_order
    ON public.experience (display_order ASC, id DESC);
CREATE INDEX IF NOT EXISTS idx_education_order
    ON public.education (display_order ASC, id DESC);
CREATE INDEX IF NOT EXISTS idx_certifications_order
    ON public.certifications (display_order ASC, id DESC);
CREATE INDEX IF NOT EXISTS idx_messages_created
    ON public.messages (created_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS idx_messages_unread
    ON public.messages (is_read) WHERE is_read = FALSE;

-- =========================================================
-- Row-Level Security (RLS)
-- All tables in public schema MUST have RLS enabled.
-- =========================================================
ALTER TABLE public.admins ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.profile ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.skills ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.experience ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.education ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.certifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.messages ENABLE ROW LEVEL SECURITY;

-- Public read-only access for portfolio showcase tables
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname='public' AND tablename='profile' AND policyname='Public read profile') THEN
        CREATE POLICY "Public read profile" ON public.profile FOR SELECT TO anon, authenticated USING (true);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname='public' AND tablename='skills' AND policyname='Public read skills') THEN
        CREATE POLICY "Public read skills" ON public.skills FOR SELECT TO anon, authenticated USING (true);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname='public' AND tablename='projects' AND policyname='Public read projects') THEN
        CREATE POLICY "Public read projects" ON public.projects FOR SELECT TO anon, authenticated USING (true);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname='public' AND tablename='experience' AND policyname='Public read experience') THEN
        CREATE POLICY "Public read experience" ON public.experience FOR SELECT TO anon, authenticated USING (true);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname='public' AND tablename='education' AND policyname='Public read education') THEN
        CREATE POLICY "Public read education" ON public.education FOR SELECT TO anon, authenticated USING (true);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname='public' AND tablename='certifications' AND policyname='Public read certifications') THEN
        CREATE POLICY "Public read certifications" ON public.certifications FOR SELECT TO anon, authenticated USING (true);
    END IF;
END $$;

-- Note: public.admins and public.messages intentionally have NO anon/authenticated policies.
-- They are strictly accessible only through the Flask backend database connection.
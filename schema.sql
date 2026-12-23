CREATE DATABASE IF NOT EXISTS portfolio_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE portfolio_db;

CREATE TABLE IF NOT EXISTS admins (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(80) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS profile (
    id INT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    tagline VARCHAR(255) NOT NULL,
    availability_text VARCHAR(120) DEFAULT 'Open to AI/ML & Data Science Roles',
    bio TEXT,
    email VARCHAR(160),
    location VARCHAR(120),
    github_url VARCHAR(255),
    linkedin_url VARCHAR(255),
    twitter_url VARCHAR(255),
    kaggle_url VARCHAR(255),
    profile_image VARCHAR(255),
    resume_url VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS skills (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(80) NOT NULL,
    category VARCHAR(80) NOT NULL,
    icon VARCHAR(80) DEFAULT 'bi-code-slash',
    display_order INT DEFAULT 0
);

CREATE TABLE IF NOT EXISTS projects (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(140) NOT NULL,
    description TEXT NOT NULL,
    category VARCHAR(60) NOT NULL,
    tech_stack VARCHAR(255),
    thumbnail_url VARCHAR(255),
    github_url VARCHAR(255),
    live_url VARCHAR(255),
    is_featured TINYINT(1) DEFAULT 0,
    display_order INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS experience (
    id INT AUTO_INCREMENT PRIMARY KEY,
    role VARCHAR(140) NOT NULL,
    company VARCHAR(140) NOT NULL,
    location VARCHAR(120),
    period VARCHAR(80) NOT NULL,
    description TEXT,
    highlights TEXT,
    display_order INT DEFAULT 0
);

CREATE TABLE IF NOT EXISTS education (
    id INT AUTO_INCREMENT PRIMARY KEY,
    degree VARCHAR(160) NOT NULL,
    institution VARCHAR(160) NOT NULL,
    location VARCHAR(120),
    period VARCHAR(80) NOT NULL,
    description TEXT,
    display_order INT DEFAULT 0
);

CREATE TABLE IF NOT EXISTS certifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(160) NOT NULL,
    issuer VARCHAR(140) NOT NULL,
    issue_date VARCHAR(60),
    credential_id VARCHAR(100),
    credential_url VARCHAR(255),
    image_url VARCHAR(255),
    description TEXT,
    display_order INT DEFAULT 0
);

CREATE TABLE IF NOT EXISTS messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(160) NOT NULL,
    subject VARCHAR(200),
    message TEXT NOT NULL,
    is_read TINYINT(1) DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

# CareerPath — Fresher Career Intelligence Guide

A locally-hosted career intelligence tool for freshers and early-career candidates in India.
Runs entirely on your machine — no cloud, no data leaving your computer.

> **New here?** See [RUNGUIDE.md](RUNGUIDE.md) for the full step-by-step setup and troubleshooting guide.

## Tech Stack
- **Frontend**: React 18 + Vite (port 3000)
- **Backend**: Python Flask (port 5000)
- **Database**: MySQL 8.x (port 3306)

## Prerequisites
- Python 3.11+
- Node.js 18+
- MySQL 8.x

## Setup

### 1. Database
```sql
CREATE DATABASE careerpath CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'careerpath_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT SELECT, INSERT, UPDATE, DELETE ON careerpath.* TO 'careerpath_user'@'localhost';
FLUSH PRIVILEGES;
```

### 2. Backend
```bash
cd backend
pip install -r requirements.txt
cp ../.env.example .env   # fill in your values
python -m flask --app run db create   # or run schema.sql manually
python seeds/seed_roles.py
python seeds/seed_job_sources.py
python seeds/seed_sample_jobs.py
```

### 3. Frontend
```bash
cd frontend
npm install
```

## Running

**Backend** (terminal 1):
```bash
cd backend
python run.py
```

**Frontend** (terminal 2):
```bash
cd frontend
npm run dev
```

## Running Tests
```bash
python -m pytest backend/tests/ -v
```

## Environment Variables
See `.env.example` for all required variables.

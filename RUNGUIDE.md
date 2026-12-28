# CareerPath — Run Guide

## ⚡ Quick Commands (copy-paste in order)

```powershell
pip install -r backend/requirements.txt
python backend/scripts/setup_db.py
python backend/seeds/seed_roles.py
python backend/seeds/seed_job_sources.py
python backend/seeds/seed_sample_jobs.py
cd frontend
npm install
cd ..
python backend/run.py
```

```powershell
cd frontend
npm run dev
```

---

Everything you need to get the application running from scratch on a **Windows machine**.

---

## What you need installed first

| Requirement | Version | Download |
|---|---|---|
| Python | 3.11 or newer | https://www.python.org/downloads/ |
| Node.js | 18 or newer | https://nodejs.org/ |
| MySQL | 8.x | https://dev.mysql.com/downloads/installer/ |
| Git | any | https://git-scm.com/ |

Verify your versions before starting:

```bash
python --version       # should say 3.11+
node --version         # should say v18+
mysql --version        # should say 8.x
```

---

## Quick start (automated)

The fastest path uses the included setup script. Open a terminal in the
project root (the folder that contains `backend/` and `frontend/`) and run:

```bash
# Step 1 — install Python dependencies
pip install -r backend/requirements.txt

# Step 2 — set up the database, create all tables, and seed data
#           (edit DB credentials inside the script if needed)
python backend/scripts/setup_db.py

# Step 3 — seed career roles and sample job data
python backend/seeds/seed_roles.py
python backend/seeds/seed_job_sources.py
python backend/seeds/seed_sample_jobs.py

# Step 4 — install frontend dependencies
cd frontend
npm install
cd ..
```

After that, skip to **[Running the servers](#running-the-servers)**.

---

## Manual setup (step by step)

Use this path if the automated script fails or you want full control.

### 1. Clone the repository

```bash
git clone <repository-url>
cd careerpath
```

### 2. Create the database

Open MySQL as root and run:

```sql
CREATE DATABASE CaareerPath
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER 'careerpath_user'@'localhost'
  IDENTIFIED BY 'careerpath_pass';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, INDEX, ALTER
  ON CaareerPath.*
  TO 'careerpath_user'@'localhost';

FLUSH PRIVILEGES;
```

> **Note:** The database name is `CaareerPath` (two a's) — match this exactly.

### 3. Configure environment variables

Copy the example file and fill in your values:

```bash
cp .env.example .env
```

Open `.env` and update these three lines:

```
DATABASE_URL=mysql+pymysql://careerpath_user:careerpath_pass@localhost:3306/CaareerPath
SECRET_KEY=any-random-32-character-string-here
UPLOAD_DIR=uploads
```

Generate a good SECRET_KEY with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### 4. Install Python dependencies

From the project root:

```bash
pip install -r backend/requirements.txt
```

> On Windows, `python-magic-bin` provides MIME detection without needing to install
> the native `libmagic` library separately. It is already in `requirements.txt`.

### 5. Create all database tables

```bash
python -c "
import sys; sys.path.insert(0, '.')
from dotenv import load_dotenv; load_dotenv()
from backend.app import create_app, db
app = create_app()
with app.app_context():
    db.create_all()
    print('Tables created.')
"
```

### 6. Seed reference data

Run these three scripts from the project root:

```bash
python backend/seeds/seed_roles.py
python backend/seeds/seed_job_sources.py
python backend/seeds/seed_sample_jobs.py
```

Expected output:
```
Seeding complete.
Job sources seeded.
Sample jobs seeded.
```

### 7. Install frontend dependencies

```bash
cd frontend
npm install
cd ..
```

---

## Running the servers

You need **two terminals open at the same time**.

### Terminal 1 — Flask backend

```bash
# From the project root
python backend/run.py
```

Expected output:
```
 * Serving Flask app 'backend.app'
 * Running on http://127.0.0.1:5000
 * Debugger is active!
```

### Terminal 2 — React frontend

```bash
# From the project root
cd frontend
npm run dev
```

Expected output:
```
  VITE v5.x.x  ready in 400 ms
  ➜  Local:   http://localhost:3000/
```

### Open the app

Go to **http://localhost:3000** in your browser.

---

## Running tests

```bash
# From the project root
python -m pytest backend/tests/ -v
```

Expected: `32 passed` (all tests use an in-memory SQLite database — no live MySQL needed).

---

## User journey (how to use the app)

```
1. Upload Resume     →  http://localhost:3000/upload
2. Review Profile    →  http://localhost:3000/profile
3. Career Paths      →  http://localhost:3000/recommendations
4. Match Analysis    →  http://localhost:3000/match
5. Job Discovery     →  http://localhost:3000/jobs
6. Skill Evidence    →  http://localhost:3000/evidence
7. Market Pulse      →  http://localhost:3000/pulse
8. Learning Roadmap  →  http://localhost:3000/roadmap
9. Apply Guidance    →  http://localhost:3000/guidance
```

Work through the steps in order — each stage uses data from the previous one.

---

## Project structure

```
careerpath/
├── backend/
│   ├── app/
│   │   ├── blueprints/     Flask route handlers (one per feature)
│   │   ├── models.py       SQLAlchemy ORM models (19 tables)
│   │   ├── services/       Business logic (extractor, recommender, etc.)
│   │   └── utils/          Shared validators and helpers
│   ├── migrations/
│   │   └── schema.sql      Raw MySQL DDL (reference only)
│   ├── scripts/
│   │   ├── setup_db.py     One-time DB setup script
│   │   └── smoke_test.py   Live API smoke test
│   ├── seeds/              Seed scripts for roles, sources, sample jobs
│   ├── tests/              Pytest test suite (32 tests)
│   ├── requirements.txt    Python dependencies
│   └── run.py              Development server entry point
├── frontend/
│   ├── src/
│   │   ├── components/     Reusable UI components
│   │   ├── context/        CandidateContext (global session state)
│   │   ├── pages/          One page component per pipeline stage
│   │   └── services/       Axios API client
│   ├── package.json
│   └── vite.config.js
├── .env.example            Template for environment variables
├── .env                    Your local config (never commit this)
├── README.md               Project overview
└── RUNGUIDE.md             This file
```

---

## Environment variables reference

| Variable | Required | Example | Description |
|---|---|---|---|
| `DATABASE_URL` | Yes | `mysql+pymysql://user:pass@localhost:3306/CaareerPath` | MySQL connection string |
| `SECRET_KEY` | Yes | `a3f8...` (32 hex chars) | Flask session signing key |
| `UPLOAD_DIR` | Yes | `uploads` | Folder where resume files are stored |

---

## Troubleshooting

### `ModuleNotFoundError: No module named 'backend'`

Run the server from the **project root**, not from inside `backend/`:

```bash
# Correct
python backend/run.py

# Wrong
cd backend
python run.py
```

---

### `Access denied for user 'careerpath_user'`

Re-run the GRANT statement from MySQL root:

```sql
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, INDEX, ALTER
  ON CaareerPath.*
  TO 'careerpath_user'@'localhost';
FLUSH PRIVILEGES;
```

---

### `CREATE command denied` during `db.create_all()`

The app user lacks DDL privileges. Run the grant above, or use the
`setup_db.py` script which runs table creation as root automatically.

---

### Port 5000 already in use

```bash
# Find what's using it
netstat -ano | findstr :5000

# Kill by PID
taskkill /PID <pid> /F
```

---

### Port 3000 already in use

The Vite config sets `strictPort: false` by default — it will automatically
try 3001, 3002, etc. Check the terminal output for the actual URL.

---

### Resume extraction returns empty fields

Common causes:
- **Image-based PDF** — scanned resumes have no text layer; use a text-based PDF or DOCX.
- **Heavily formatted resume** — multi-column layouts from Canva/Word templates can confuse text extraction. Use a simple single-column format for best results.
- **Non-standard section headings** — the extractor looks for headings like `Skills`, `Experience`, `Education`. Rename your sections to match if extraction is poor.

---

### Tests fail with database errors

Tests use an in-memory SQLite database — they do **not** require MySQL to be running.
If tests fail, check:

```bash
pip install -r backend/requirements.txt   # ensure all deps are installed
python -m pytest backend/tests/ -v --tb=long   # see full error output
```

---

## Stopping the servers

Press `Ctrl + C` in each terminal window.

---

## Re-seeding the database

If you want to reset all seed data:

```sql
-- In MySQL as root
USE CaareerPath;
DELETE FROM role_skills;
DELETE FROM career_roles;
DELETE FROM job_listings;
DELETE FROM job_sources;
DELETE FROM skills;
```

Then re-run the seed scripts.

---

## Notes

- The app runs entirely on your local machine. No data is sent to any external server.
- Resume files are stored in the `uploads/` folder (created automatically).
- Delete your data at any time from the Profile Review page → "Delete My Data".
- Job listings in the sample data are illustrative. For live listings, visit the
  source platforms directly: Naukri, LinkedIn Jobs, Indeed India, Foundit,
  Internshala, Wellfound, NCS.

"""
Seed the job_sources table with the seven Approved Sources.

Usage:
    python backend/seeds/seed_job_sources.py

The script is idempotent: re-running it will not create duplicate rows.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from dotenv import load_dotenv

load_dotenv()

from backend.app import create_app, db
from backend.app.models import JobSource

SOURCES = [
    ("Naukri", "https://www.naukri.com"),
    ("LinkedIn Jobs", "https://www.linkedin.com/jobs"),
    ("Indeed India", "https://in.indeed.com"),
    ("Foundit", "https://www.foundit.in"),
    ("Internshala", "https://internshala.com"),
    ("Wellfound", "https://wellfound.com"),
    ("NCS", "https://www.ncs.gov.in"),
]


def seed():
    app = create_app()
    with app.app_context():
        db.create_all()
        for name, base_url in SOURCES:
            existing = db.session.query(JobSource).filter_by(source_name=name).first()
            if existing is None:
                source = JobSource(source_name=name, base_url=base_url, is_active=True)
                db.session.add(source)
        db.session.commit()
        print("Job sources seeded.")


if __name__ == "__main__":
    seed()

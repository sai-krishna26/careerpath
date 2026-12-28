"""
Seed sample job listings across approved cities.

Usage:
    python backend/seeds/seed_sample_jobs.py

The script is idempotent: re-running it will not create duplicate rows.
"""
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from dotenv import load_dotenv

load_dotenv()

from backend.app import create_app, db
from backend.app.models import CareerRole, JobListing, JobSource

APPROVED_CITIES = [
    "Bengaluru",
    "Hyderabad",
    "Chennai",
    "Mysuru",
    "Mangaluru",
    "Kochi",
    "Coimbatore",
    "Mumbai",
    "Pune",
    "Remote/WFH",
]

SAMPLE_JOBS = [
    {
        "job_title": "Frontend Developer",
        "company_name": "TechCorp India",
        "city": "Bengaluru",
        "work_mode": "Hybrid",
        "exp_required_min": 0,
        "qual_requirement": "B.Tech",
        "source_url": "https://www.naukri.com/frontend-developer-bengaluru",
        "source_name": "Naukri",
        "role_name": "Frontend Developer",
    },
    {
        "job_title": "Software Engineer (Backend)",
        "company_name": "InfoSystems Ltd",
        "city": "Hyderabad",
        "work_mode": "On-site",
        "exp_required_min": 0,
        "qual_requirement": "B.Tech/B.E.",
        "source_url": "https://www.linkedin.com/jobs/backend-engineer-hyderabad",
        "source_name": "LinkedIn Jobs",
        "role_name": "Software Engineer (Backend)",
    },
    {
        "job_title": "Data Analyst",
        "company_name": "DataWorks Chennai",
        "city": "Chennai",
        "work_mode": "On-site",
        "exp_required_min": 0,
        "qual_requirement": "B.Sc/B.Tech",
        "source_url": "https://in.indeed.com/data-analyst-chennai",
        "source_name": "Indeed India",
        "role_name": "Data Analyst",
    },
    {
        "job_title": "Full Stack Developer",
        "company_name": "MysoreDigital",
        "city": "Mysuru",
        "work_mode": "Hybrid",
        "exp_required_min": 0,
        "qual_requirement": "B.Tech",
        "source_url": "https://www.foundit.in/fullstack-mysuru",
        "source_name": "Foundit",
        "role_name": "Full Stack Developer",
    },
    {
        "job_title": "QA Engineer Intern",
        "company_name": "MangaloreTech",
        "city": "Mangaluru",
        "work_mode": "On-site",
        "exp_required_min": 0,
        "qual_requirement": "B.Tech/BCA",
        "source_url": "https://internshala.com/qa-intern-mangaluru",
        "source_name": "Internshala",
        "role_name": "QA Engineer",
    },
    {
        "job_title": "DevOps Engineer",
        "company_name": "CloudKochi",
        "city": "Kochi",
        "work_mode": "Hybrid",
        "exp_required_min": 1,
        "qual_requirement": "B.Tech",
        "source_url": "https://wellfound.com/devops-kochi",
        "source_name": "Wellfound",
        "role_name": "DevOps Engineer",
    },
    {
        "job_title": "Data Scientist",
        "company_name": "AI Labs Coimbatore",
        "city": "Coimbatore",
        "work_mode": "On-site",
        "exp_required_min": 0,
        "qual_requirement": "B.Sc/B.Tech",
        "source_url": "https://www.ncs.gov.in/data-scientist-coimbatore",
        "source_name": "NCS",
        "role_name": "Data Scientist",
    },
    {
        "job_title": "Mobile Developer (Android)",
        "company_name": "MumbaiApps",
        "city": "Mumbai",
        "work_mode": "On-site",
        "exp_required_min": 0,
        "qual_requirement": "B.Tech/BCA",
        "source_url": "https://www.naukri.com/android-developer-mumbai",
        "source_name": "Naukri",
        "role_name": "Mobile Developer (Android)",
    },
    {
        "job_title": "Frontend Developer",
        "company_name": "PuneTech Solutions",
        "city": "Pune",
        "work_mode": "Remote",
        "exp_required_min": 0,
        "qual_requirement": "B.Tech/B.E.",
        "source_url": "https://www.linkedin.com/jobs/frontend-pune",
        "source_name": "LinkedIn Jobs",
        "role_name": "Frontend Developer",
    },
    {
        "job_title": "Full Stack Developer",
        "company_name": "RemoteFirst Inc",
        "city": "Remote/WFH",
        "work_mode": "Remote",
        "exp_required_min": 0,
        "qual_requirement": "B.Tech",
        "source_url": "https://in.indeed.com/fullstack-remote",
        "source_name": "Indeed India",
        "role_name": "Full Stack Developer",
    },
    {
        "job_title": "Software Engineer (Backend)",
        "company_name": "BangaloreSoft",
        "city": "Bengaluru",
        "work_mode": "On-site",
        "exp_required_min": 0,
        "qual_requirement": "B.Tech",
        "source_url": "https://www.foundit.in/backend-bengaluru",
        "source_name": "Foundit",
        "role_name": "Software Engineer (Backend)",
    },
    {
        "job_title": "Data Analyst Trainee",
        "company_name": "HydAnalytics",
        "city": "Hyderabad",
        "work_mode": "Hybrid",
        "exp_required_min": 0,
        "qual_requirement": "B.Sc/B.Tech/BCA",
        "source_url": "https://internshala.com/data-analyst-hyderabad",
        "source_name": "Internshala",
        "role_name": "Data Analyst",
    },
    {
        "job_title": "QA Engineer",
        "company_name": "TestRight Pune",
        "city": "Pune",
        "work_mode": "On-site",
        "exp_required_min": 1,
        "qual_requirement": "B.Tech/BCA",
        "source_url": "https://wellfound.com/qa-pune",
        "source_name": "Wellfound",
        "role_name": "QA Engineer",
    },
    {
        "job_title": "DevOps Intern",
        "company_name": "CloudBengaluru",
        "city": "Bengaluru",
        "work_mode": "Hybrid",
        "exp_required_min": 0,
        "qual_requirement": "B.Tech",
        "source_url": "https://www.ncs.gov.in/devops-bengaluru",
        "source_name": "NCS",
        "role_name": "DevOps Engineer",
    },
    {
        "job_title": "Data Scientist",
        "company_name": "MumbaiML",
        "city": "Mumbai",
        "work_mode": "Hybrid",
        "exp_required_min": 0,
        "qual_requirement": "B.Sc/B.Tech",
        "source_url": "https://www.naukri.com/data-scientist-mumbai",
        "source_name": "Naukri",
        "role_name": "Data Scientist",
    },
]


def seed():
    app = create_app()
    with app.app_context():
        db.create_all()
        now = datetime.utcnow()
        for job_def in SAMPLE_JOBS:
            source = db.session.query(JobSource).filter_by(
                source_name=job_def["source_name"]
            ).first()
            if source is None:
                source = JobSource(
                    source_name=job_def["source_name"],
                    base_url=f"https://example.com/{job_def['source_name'].lower()}",
                    is_active=True,
                )
                db.session.add(source)
                db.session.flush()

            role = db.session.query(CareerRole).filter_by(
                role_name=job_def["role_name"]
            ).first()

            existing = db.session.query(JobListing).filter_by(
                source_url=job_def["source_url"]
            ).first()
            if existing is None:
                listing = JobListing(
                    source_id=source.source_id,
                    role_id=role.role_id if role else None,
                    job_title=job_def["job_title"],
                    company_name=job_def["company_name"],
                    city=job_def["city"],
                    work_mode=job_def["work_mode"],
                    exp_required_min=job_def["exp_required_min"],
                    exp_required_max=job_def["exp_required_min"] + 2,
                    qual_requirement=job_def["qual_requirement"],
                    source_url=job_def["source_url"],
                    verification_label="Unverified",
                    retrieved_at=now,
                )
                db.session.add(listing)

        db.session.commit()
        print("Sample jobs seeded.")


if __name__ == "__main__":
    seed()

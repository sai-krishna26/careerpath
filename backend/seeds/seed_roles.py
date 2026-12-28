"""
Seed script for career_roles and role_skills tables.

Usage:
    python backend/seeds/seed_roles.py

The script is idempotent: re-running it will not create duplicate rows.
"""
import os
import sys

# Allow running from any working directory
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from dotenv import load_dotenv

load_dotenv()

from backend.app import create_app, db
from backend.app.models import CareerRole, RoleSkill, Skill

# ---------------------------------------------------------------------------
# Role definitions
# ---------------------------------------------------------------------------

ROLES = [
    {
        "role_name": "Software Engineer (Backend)",
        "min_qual_level": "B.Tech/B.E./BCA or equivalent",
        "required": ["Python", "SQL", "REST APIs", "Git", "Data Structures", "Algorithms"],
        "preferred": ["Docker", "AWS", "Redis", "Django", "Flask"],
    },
    {
        "role_name": "Frontend Developer",
        "min_qual_level": "B.Tech/B.E./BCA or equivalent",
        "required": ["HTML", "CSS", "JavaScript", "React", "Git"],
        "preferred": ["TypeScript", "Redux", "Tailwind CSS", "Webpack", "Figma"],
    },
    {
        "role_name": "Data Analyst",
        "min_qual_level": "B.Sc/B.Tech/BCA or equivalent",
        "required": ["Python", "SQL", "Excel", "Data Visualization", "Statistics"],
        "preferred": ["Power BI", "Tableau", "Pandas", "NumPy", "R"],
    },
    {
        "role_name": "Full Stack Developer",
        "min_qual_level": "B.Tech/B.E./BCA or equivalent",
        "required": ["Python", "JavaScript", "SQL", "React", "REST APIs", "Git"],
        "preferred": ["Node.js", "Docker", "TypeScript", "MongoDB"],
    },
    {
        "role_name": "QA Engineer",
        "min_qual_level": "B.Tech/B.E./BCA or equivalent",
        "required": ["Manual Testing", "Test Cases", "Bug Reporting", "SQL", "Selenium"],
        "preferred": ["Automation Testing", "Python", "JIRA", "Postman", "CI/CD"],
    },
    {
        "role_name": "DevOps Engineer",
        "min_qual_level": "B.Tech/B.E./BCA or equivalent",
        "required": ["Linux", "Git", "Docker", "CI/CD", "Bash"],
        "preferred": ["Kubernetes", "Terraform", "AWS", "Ansible", "Jenkins"],
    },
    {
        "role_name": "Data Scientist",
        "min_qual_level": "B.Sc/B.Tech/BCA or equivalent",
        "required": ["Python", "Machine Learning", "Statistics", "SQL", "Pandas", "NumPy"],
        "preferred": ["TensorFlow", "Scikit-learn", "Deep Learning", "R", "Spark"],
    },
    {
        "role_name": "Mobile Developer (Android)",
        "min_qual_level": "B.Tech/B.E./BCA or equivalent",
        "required": ["Java", "Android SDK", "Git", "REST APIs", "SQL"],
        "preferred": ["Kotlin", "Firebase", "Jetpack Compose", "Room DB", "Material Design"],
    },
]


def _get_or_create_skill(skill_name: str) -> Skill:
    """Return existing Skill or create a new one."""
    skill = db.session.query(Skill).filter(
        db.func.lower(Skill.skill_name) == skill_name.lower()
    ).first()
    if skill is None:
        skill = Skill(skill_name=skill_name)
        db.session.add(skill)
        db.session.flush()
    return skill


def _get_or_create_role_skill(role: CareerRole, skill: Skill, importance: str) -> RoleSkill:
    """Return existing RoleSkill or create a new one."""
    rs = db.session.query(RoleSkill).filter_by(
        role_id=role.role_id, skill_id=skill.skill_id, importance=importance
    ).first()
    if rs is None:
        rs = RoleSkill(role_id=role.role_id, skill_id=skill.skill_id, importance=importance)
        db.session.add(rs)
    return rs


def seed():
    app = create_app()
    with app.app_context():
        db.create_all()

        for role_def in ROLES:
            # Get-or-create CareerRole
            role = db.session.query(CareerRole).filter_by(
                role_name=role_def["role_name"]
            ).first()
            if role is None:
                role = CareerRole(
                    role_name=role_def["role_name"],
                    min_qual_level=role_def["min_qual_level"],
                )
                db.session.add(role)
                db.session.flush()
            else:
                role.min_qual_level = role_def["min_qual_level"]

            # Required skills
            for skill_name in role_def["required"]:
                skill = _get_or_create_skill(skill_name)
                _get_or_create_role_skill(role, skill, "required")

            # Preferred skills
            for skill_name in role_def["preferred"]:
                skill = _get_or_create_skill(skill_name)
                _get_or_create_role_skill(role, skill, "preferred")

        db.session.commit()
        print("Seeding complete.")


if __name__ == "__main__":
    seed()

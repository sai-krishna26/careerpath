"""
Phase 3 tests — Career Recommendations.

Uses pytest + Flask test client with an in-memory SQLite database.
No real database connection is required.
"""
import pytest

from backend.app import create_app, db as _db
from backend.app.models import (
    CareerRecommendation,
    CareerRole,
    CandidateProfile,
    CandidateSkill,
    Qualification,
    Resume,
    RoleSkill,
    Skill,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def app():
    """Flask app backed by an in-memory SQLite database."""
    _app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        }
    )
    with _app.app_context():
        _db.create_all()
        _seed_roles(_db)
        yield _app
        _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _seed_roles(db):
    """Seed a small set of roles with required/preferred skills."""
    roles_data = [
        {
            "role_name": "Software Engineer (Backend)",
            "min_qual_level": "B.Tech/B.E./BCA or equivalent",
            "required": ["Python", "SQL", "REST APIs", "Git", "Data Structures", "Algorithms"],
            "preferred": ["Docker", "AWS", "Redis"],
        },
        {
            "role_name": "Frontend Developer",
            "min_qual_level": "B.Tech/B.E./BCA or equivalent",
            "required": ["HTML", "CSS", "JavaScript", "React", "Git"],
            "preferred": ["TypeScript", "Redux", "Tailwind CSS"],
        },
        {
            "role_name": "Data Analyst",
            "min_qual_level": "B.Sc/B.Tech/BCA or equivalent",
            "required": ["Python", "SQL", "Excel", "Data Visualization", "Statistics"],
            "preferred": ["Power BI", "Tableau", "Pandas"],
        },
        {
            "role_name": "Full Stack Developer",
            "min_qual_level": "B.Tech/B.E./BCA or equivalent",
            "required": ["Python", "JavaScript", "SQL", "React", "REST APIs", "Git"],
            "preferred": ["Node.js", "Docker", "TypeScript"],
        },
        {
            "role_name": "DevOps Engineer",
            "min_qual_level": "B.Tech/B.E./BCA or equivalent",
            "required": ["Linux", "Git", "Docker", "CI/CD", "Bash"],
            "preferred": ["Kubernetes", "Terraform", "AWS"],
        },
    ]

    skill_cache: dict[str, Skill] = {}

    def _get_or_create_skill(name: str) -> Skill:
        lower = name.lower()
        if lower in skill_cache:
            return skill_cache[lower]
        skill = db.session.query(Skill).filter(
            db.func.lower(Skill.skill_name) == lower
        ).first()
        if skill is None:
            skill = Skill(skill_name=name)
            db.session.add(skill)
            db.session.flush()
        skill_cache[lower] = skill
        return skill

    for rd in roles_data:
        role = db.session.query(CareerRole).filter_by(role_name=rd["role_name"]).first()
        if role is None:
            role = CareerRole(role_name=rd["role_name"], min_qual_level=rd["min_qual_level"])
            db.session.add(role)
            db.session.flush()
        for skill_name in rd["required"]:
            skill = _get_or_create_skill(skill_name)
            if not db.session.query(RoleSkill).filter_by(
                role_id=role.role_id, skill_id=skill.skill_id, importance="required"
            ).first():
                db.session.add(RoleSkill(role_id=role.role_id, skill_id=skill.skill_id, importance="required"))
        for skill_name in rd["preferred"]:
            skill = _get_or_create_skill(skill_name)
            if not db.session.query(RoleSkill).filter_by(
                role_id=role.role_id, skill_id=skill.skill_id, importance="preferred"
            ).first():
                db.session.add(RoleSkill(role_id=role.role_id, skill_id=skill.skill_id, importance="preferred"))

    db.session.commit()


def _create_profile(app, skill_names: list[str], full_name: str = "Test User") -> int:
    """Create a minimal candidate profile with the given skills; return profile_id."""
    with app.app_context():
        # Create a fake resume row
        resume = Resume(
            original_name="test.pdf",
            stored_path="/tmp/test.pdf",
            mime_type="application/pdf",
            file_size_bytes=1024,
            raw_text="",
        )
        _db.session.add(resume)
        _db.session.flush()

        profile = CandidateProfile(
            resume_id=resume.resume_id,
            full_name=full_name,
            email="test@example.com",
            experience_level="Fresher",
            total_exp_months=6,
        )
        _db.session.add(profile)
        _db.session.flush()

        # Highest qualification
        qual = Qualification(
            profile_id=profile.profile_id,
            degree="B.Tech",
            field_of_study="Computer Science",
            is_highest=True,
        )
        _db.session.add(qual)

        # Skills
        for skill_name in skill_names:
            skill = _db.session.query(Skill).filter(
                _db.func.lower(Skill.skill_name) == skill_name.lower()
            ).first()
            if skill is None:
                skill = Skill(skill_name=skill_name)
                _db.session.add(skill)
                _db.session.flush()
            cs = CandidateSkill(
                profile_id=profile.profile_id,
                skill_id=skill.skill_id,
                source="extracted",
            )
            _db.session.add(cs)

        _db.session.commit()
        return profile.profile_id


# ---------------------------------------------------------------------------
# Test 1 — recommendation count
# ---------------------------------------------------------------------------


def test_recommendations_count(app, client):
    """
    Seed a profile with 3 skills; call the recommender endpoint;
    assert 3 ≤ len(recs) ≤ 5.
    """
    profile_id = _create_profile(app, ["Python", "SQL", "Git"])
    resp = client.get(f"/api/career/recommendations/{profile_id}")
    assert resp.status_code == 200
    body = resp.get_json()
    recs = body["recommendations"]
    assert 3 <= len(recs) <= 5, f"Expected 3–5 recommendations, got {len(recs)}"


# ---------------------------------------------------------------------------
# Test 2 — recommendations sorted descending
# ---------------------------------------------------------------------------


def test_recommendations_sorted_descending(app, client):
    """
    Returned recommendations must be sorted by alignment_pct descending.
    """
    profile_id = _create_profile(app, ["Python", "SQL", "Git", "React", "JavaScript"])
    resp = client.get(f"/api/career/recommendations/{profile_id}")
    assert resp.status_code == 200
    recs = resp.get_json()["recommendations"]
    scores = [r["alignment_pct"] for r in recs]
    assert scores == sorted(scores, reverse=True), (
        f"Recommendations not sorted descending: {scores}"
    )


# ---------------------------------------------------------------------------
# Test 3 — recommendations completeness
# ---------------------------------------------------------------------------


def test_recommendations_completeness(app, client):
    """
    Every recommendation must have a non-empty reason_text and
    alignment_pct in [0, 100].
    """
    profile_id = _create_profile(app, ["Python", "Docker", "Linux"])
    resp = client.get(f"/api/career/recommendations/{profile_id}")
    assert resp.status_code == 200
    recs = resp.get_json()["recommendations"]
    for rec in recs:
        assert rec.get("reason_text"), (
            f"Empty reason_text for role {rec.get('role_name')}"
        )
        pct = rec.get("alignment_pct")
        assert pct is not None, "alignment_pct is None"
        assert 0 <= float(pct) <= 100, (
            f"alignment_pct {pct} out of range [0, 100]"
        )


# ---------------------------------------------------------------------------
# Test 4 — POST /api/career/select with missing role_id → 400
# ---------------------------------------------------------------------------


def test_select_career_missing_fields(client):
    """POST /api/career/select with missing role_id must return 400."""
    resp = client.post(
        "/api/career/select",
        json={"profile_id": 1},  # role_id omitted
        content_type="application/json",
    )
    assert resp.status_code == 400, (
        f"Expected 400 for missing role_id, got {resp.status_code}"
    )
    body = resp.get_json()
    assert "error" in body


# ---------------------------------------------------------------------------
# Test 5 — bias-free scoring
# ---------------------------------------------------------------------------


def test_bias_free_scoring(app, client):
    """
    Two profiles identical in skills/qualifications but with different names
    must receive identical alignment_pct for every common role.
    """
    skills = ["Python", "SQL", "Git"]
    profile_id_a = _create_profile(app, skills, full_name="Alice Smith")
    profile_id_b = _create_profile(app, skills, full_name="Bob Johnson")

    resp_a = client.get(f"/api/career/recommendations/{profile_id_a}")
    resp_b = client.get(f"/api/career/recommendations/{profile_id_b}")

    assert resp_a.status_code == 200
    assert resp_b.status_code == 200

    recs_a = {r["role_name"]: r["alignment_pct"] for r in resp_a.get_json()["recommendations"]}
    recs_b = {r["role_name"]: r["alignment_pct"] for r in resp_b.get_json()["recommendations"]}

    # Compare alignment scores for all roles that appear in both responses
    common_roles = set(recs_a) & set(recs_b)
    assert common_roles, "No common roles to compare — check seed data"

    for role_name in common_roles:
        assert float(recs_a[role_name]) == float(recs_b[role_name]), (
            f"Bias detected: role '{role_name}' scored differently: "
            f"Alice={recs_a[role_name]}, Bob={recs_b[role_name]}"
        )

"""
Phase 4 tests — Resume Match Engine.

Uses pytest + Flask test client with an in-memory SQLite database.
No real database connection is required.

Feature: careerpath
"""
import pytest

from backend.app import create_app, db as _db
from backend.app.models import (
    CareerRole,
    CandidateProfile,
    CandidateSkill,
    Qualification,
    Resume,
    ResumeMatchResult,
    RoleSkill,
    Skill,
)
from backend.app.services.match_engine import MatchEngine, DEGREE_RANK


# ---------------------------------------------------------------------------
# App / DB fixture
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
        _seed_data(_db)
        yield _app
        _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


# ---------------------------------------------------------------------------
# Seed helpers
# ---------------------------------------------------------------------------


def _seed_data(db):
    """Create a minimal role with known required/preferred skills."""
    # Skills
    skills_data = [
        ("Python", "required"),
        ("SQL", "required"),
        ("REST APIs", "required"),
        ("Git", "required"),
        ("Docker", "preferred"),
        ("AWS", "preferred"),
    ]

    role = CareerRole(
        role_name="Backend Developer",
        min_qual_level="B.Tech/B.E./BCA or equivalent",
    )
    db.session.add(role)
    db.session.flush()

    skill_objs = {}
    for skill_name, _ in skills_data:
        s = Skill(skill_name=skill_name)
        db.session.add(s)
        db.session.flush()
        skill_objs[skill_name] = s

    for skill_name, importance in skills_data:
        db.session.add(
            RoleSkill(
                role_id=role.role_id,
                skill_id=skill_objs[skill_name].skill_id,
                importance=importance,
            )
        )

    db.session.commit()


def _create_profile(app, skill_names: list, degree: str = "B.Tech", full_name: str = "Test User") -> int:
    """Create a minimal candidate profile with the given skills; return profile_id."""
    with app.app_context():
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
            total_exp_months=12,
        )
        _db.session.add(profile)
        _db.session.flush()

        qual = Qualification(
            profile_id=profile.profile_id,
            degree=degree,
            field_of_study="Computer Science",
            is_highest=True,
        )
        _db.session.add(qual)

        for skill_name in skill_names:
            skill = _db.session.query(Skill).filter(
                _db.func.lower(Skill.skill_name) == skill_name.lower()
            ).first()
            if skill is None:
                skill = Skill(skill_name=skill_name)
                _db.session.add(skill)
                _db.session.flush()
            _db.session.add(
                CandidateSkill(
                    profile_id=profile.profile_id,
                    skill_id=skill.skill_id,
                    source="extracted",
                )
            )

        _db.session.commit()
        return profile.profile_id


def _get_role_id(app, role_name: str = "Backend Developer") -> int:
    with app.app_context():
        role = _db.session.query(CareerRole).filter_by(role_name=role_name).first()
        return role.role_id


# ---------------------------------------------------------------------------
# Test 1 — weighted score formula
# ---------------------------------------------------------------------------


def test_weighted_score_formula(app):
    """
    With known component scores, assert overall_score == expected weighted sum.

    Feature: careerpath
    """
    # Seed a profile whose skill set produces predictable component scores.
    # Role has 4 required (Python, SQL, REST APIs, Git) and 2 preferred (Docker, AWS).
    # We give the candidate: Python, SQL (2/4 required) = s_req 50
    #                        Docker              (1/2 pref) = s_pref 50
    # No project text → s_proj = 0
    # B.Tech qualifies for B.Tech role → s_edu = 100

    profile_id = _create_profile(app, ["Python", "SQL", "Docker"])
    role_id = _get_role_id(app)

    with app.app_context():
        result = MatchEngine.compute_match(profile_id, role_id)

    s_req = result["req_skills_score"]
    s_pref = result["pref_skills_score"]
    s_proj = result["project_score"]
    s_edu = result["education_score"]

    expected = round(0.60 * s_req + 0.20 * s_pref + 0.15 * s_proj + 0.05 * s_edu, 2)
    assert result["overall_score"] == expected, (
        f"overall_score {result['overall_score']} != expected {expected}"
    )

    # Also verify specific hand-calculated sub-scores for this setup:
    # 2 required matched (Python, SQL) → 50.0
    assert s_req == 50.0, f"req_skills_score should be 50.0, got {s_req}"
    # 1 preferred matched (Docker) → 50.0
    assert s_pref == 50.0, f"pref_skills_score should be 50.0, got {s_pref}"
    # B.Tech meets B.Tech requirement → 100.0
    assert s_edu == 100.0, f"education_score should be 100.0, got {s_edu}"


# ---------------------------------------------------------------------------
# Test 2 — skill classification partition
# ---------------------------------------------------------------------------


def test_skill_classification_partition(app):
    """
    For any (profile, role) pair:
      exact_match ∪ related_match ∪ missing == all role skills
      three sets are pairwise disjoint

    Feature: careerpath
    """
    profile_id = _create_profile(app, ["Python", "SQL", "API Design"])
    role_id = _get_role_id(app)

    with app.app_context():
        result = MatchEngine.compute_match(profile_id, role_id)
        role = _db.session.get(CareerRole, role_id)
        all_role_skill_ids = {rs.skill_id for rs in role.role_skills if rs.skill}

    exact_ids = {d["skill_id"] for d in result["skill_details"] if d["match_type"] == "Exact Match"}
    related_ids = {d["skill_id"] for d in result["skill_details"] if d["match_type"] == "Related Match"}
    missing_ids = {d["skill_id"] for d in result["skill_details"] if d["match_type"] == "Missing"}

    # Union equals all role skills
    union = exact_ids | related_ids | missing_ids
    assert union == all_role_skill_ids, (
        f"Union of classified skills {union} != all role skills {all_role_skill_ids}"
    )

    # Pairwise disjoint
    assert exact_ids.isdisjoint(related_ids), "Exact and Related sets overlap"
    assert exact_ids.isdisjoint(missing_ids), "Exact and Missing sets overlap"
    assert related_ids.isdisjoint(missing_ids), "Related and Missing sets overlap"

    # Total count matches
    total = len(exact_ids) + len(related_ids) + len(missing_ids)
    assert total == len(all_role_skill_ids), (
        f"Total classified {total} != total role skills {len(all_role_skill_ids)}"
    )


# ---------------------------------------------------------------------------
# Test 3 — qualification classification exhaustive
# ---------------------------------------------------------------------------


def test_qualification_classification_exhaustive(app):
    """
    Test "Meets", "Partially Meets", and "Does Not Meet" cases.
    Classification must never be null/unknown.

    Feature: careerpath
    """
    # Role text is "B.Tech/B.E./BCA or equivalent", so the bar is the lowest
    # listed degree (BCA, rank 2). A degree at or above that bar meets it.
    # Diploma is one rank below. An unlisted school qualification is two below.
    role_id = _get_role_id(app)

    cases = [
        ("B.Tech", "Meets"),
        ("B.Sc", "Meets"),
        ("Diploma", "Partially Meets"),
        ("High School", "Does Not Meet"),
    ]

    for degree, expected_class in cases:
        profile_id = _create_profile(app, ["Python"], degree=degree)
        with app.app_context():
            result = MatchEngine.compute_match(profile_id, role_id)

        edu_class = result["education_classification"]
        assert edu_class is not None, "education_classification must not be None"
        assert edu_class in ("Meets", "Partially Meets", "Does Not Meet"), (
            f"Unknown classification: {edu_class}"
        )
        assert edu_class == expected_class, (
            f"Degree '{degree}' → expected '{expected_class}', got '{edu_class}'"
        )


# ---------------------------------------------------------------------------
# Test 4 — 404 on missing profile
# ---------------------------------------------------------------------------


def test_match_endpoint_404_on_missing_profile(app, client):
    """
    GET /api/match/99999/1 must return 404 when profile does not exist.

    Feature: careerpath
    """
    role_id = _get_role_id(app)
    resp = client.get(f"/api/match/99999/{role_id}")
    assert resp.status_code == 404, (
        f"Expected 404 for missing profile, got {resp.status_code}"
    )
    body = resp.get_json()
    assert "error" in body


# ---------------------------------------------------------------------------
# Test 5 — bias-free match scoring
# ---------------------------------------------------------------------------


def test_bias_free_match_scoring(app, client):
    """
    Two profiles with identical skills and qualifications but different names
    must receive an identical overall_score for the same role.

    Feature: careerpath
    """
    skills = ["Python", "SQL", "Git"]
    profile_id_a = _create_profile(app, skills, full_name="Alice Smith")
    profile_id_b = _create_profile(app, skills, full_name="Bob Johnson")
    role_id = _get_role_id(app)

    resp_a = client.get(f"/api/match/{profile_id_a}/{role_id}")
    resp_b = client.get(f"/api/match/{profile_id_b}/{role_id}")

    assert resp_a.status_code == 200, f"Expected 200 for Alice, got {resp_a.status_code}"
    assert resp_b.status_code == 200, f"Expected 200 for Bob, got {resp_b.status_code}"

    score_a = resp_a.get_json()["overall_score"]
    score_b = resp_b.get_json()["overall_score"]

    assert float(score_a) == float(score_b), (
        f"Bias detected: Alice scored {score_a}, Bob scored {score_b} "
        f"for the same role with identical skills/qualifications."
    )

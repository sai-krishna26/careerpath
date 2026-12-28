"""
Phase 10 tests — Privacy, Security, and Integration.

Uses pytest + Flask test client with an in-memory SQLite database.
"""
from datetime import datetime, date

import pytest

from backend.app import create_app, db as _db
from backend.app.models import (
    ApplicationGuidance,
    CareerRecommendation,
    CareerRole,
    CandidateProfile,
    CandidateSkill,
    JobListing,
    JobSource,
    LayoffAnnouncement,
    LearningRoadmap,
    Qualification,
    Resume,
    ResumeMatchResult,
    RoadmapTask,
    SavedJob,
    Skill,
    SkillMatchDetail,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def app():
    _app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        }
    )
    with _app.app_context():
        _db.create_all()
        yield _app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _seed_full_profile(app):
    """Seed a complete profile with all associated records; return IDs."""
    with app.app_context():
        resume = Resume(
            original_name="test.pdf",
            stored_path="/tmp/test.pdf",
            mime_type="application/pdf",
            file_size_bytes=1024,
            raw_text="Test resume content",
        )
        _db.session.add(resume)
        _db.session.flush()

        profile = CandidateProfile(
            resume_id=resume.resume_id,
            full_name="Test Candidate",
            email="test@example.com",
            phone="9876543210",
            location="Bengaluru",
            experience_level="Fresher",
            total_exp_months=0,
        )
        _db.session.add(profile)
        _db.session.flush()

        qual = Qualification(
            profile_id=profile.profile_id,
            degree="B.Tech",
            field_of_study="Computer Science",
            institution="Test University",
            graduation_year=2024,
            is_highest=True,
        )
        _db.session.add(qual)

        skill = Skill(skill_name="Python")
        _existing_skill = _db.session.query(Skill).filter_by(skill_name="Python").first()
        if _existing_skill is None:
            _db.session.add(skill)
            _db.session.flush()
        else:
            skill = _existing_skill

        candidate_skill = CandidateSkill(
            profile_id=profile.profile_id,
            skill_id=skill.skill_id,
            source="extracted",
        )
        _db.session.add(candidate_skill)

        role = _db.session.query(CareerRole).filter_by(role_name="Software Engineer (Backend)").first()
        if role is None:
            role = CareerRole(role_name="Software Engineer (Backend)", min_qual_level="B.Tech")
            _db.session.add(role)
            _db.session.flush()

        rec = CareerRecommendation(
            profile_id=profile.profile_id,
            role_id=role.role_id,
            rank_order=1,
            alignment_pct=75.0,
            reason_text="Good match",
            selected_at=datetime.utcnow(),
        )
        _db.session.add(rec)

        match_result = ResumeMatchResult(
            profile_id=profile.profile_id,
            role_id=role.role_id,
            overall_score=75.0,
            req_skills_score=80.0,
            pref_skills_score=50.0,
            project_score=0.0,
            education_score=100.0,
        )
        _db.session.add(match_result)
        _db.session.flush()

        smd = SkillMatchDetail(
            match_id=match_result.match_id,
            skill_id=skill.skill_id,
            match_type="Exact Match",
            importance="required",
        )
        _db.session.add(smd)

        _db.session.commit()

        return {
            "resume_id": resume.resume_id,
            "profile_id": profile.profile_id,
            "role_id": role.role_id,
            "match_id": match_result.match_id,
            "skill_id": skill.skill_id,
        }


# ---------------------------------------------------------------------------
# Test 1: Full data deletion
# ---------------------------------------------------------------------------

def test_full_data_deletion(app, client):
    ids = _seed_full_profile(app)
    profile_id = ids["profile_id"]

    resp = client.delete(
        f"/api/data/{profile_id}",
        json={"confirmation_token": "DELETE_MY_DATA"},
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert "deleted" in body["message"].lower()

    with app.app_context():
        assert _db.session.get(CandidateProfile, profile_id) is None
        assert _db.session.get(Resume, ids["resume_id"]) is None
        assert _db.session.query(CandidateSkill).filter_by(profile_id=profile_id).count() == 0
        assert _db.session.query(Qualification).filter_by(profile_id=profile_id).count() == 0
        assert _db.session.query(CareerRecommendation).filter_by(profile_id=profile_id).count() == 0
        assert _db.session.query(ResumeMatchResult).filter_by(profile_id=profile_id).count() == 0
        assert _db.session.query(SkillMatchDetail).filter_by(match_id=ids["match_id"]).count() == 0


# ---------------------------------------------------------------------------
# Test 2: Deletion with wrong token → 400
# ---------------------------------------------------------------------------

def test_deletion_wrong_token(app, client):
    ids = _seed_full_profile(app)
    profile_id = ids["profile_id"]

    resp = client.delete(
        f"/api/data/{profile_id}",
        json={"confirmation_token": "WRONG_TOKEN"},
    )
    assert resp.status_code == 400
    assert "error" in resp.get_json()

    # Profile should still exist
    with app.app_context():
        assert _db.session.get(CandidateProfile, profile_id) is not None


# ---------------------------------------------------------------------------
# Test 3: Guidance templates count
# ---------------------------------------------------------------------------

def test_guidance_templates_count(app, client):
    ids = _seed_full_profile(app)
    profile_id = ids["profile_id"]

    resp = client.get(f"/api/guidance/templates/{profile_id}")
    assert resp.status_code == 200
    templates = resp.get_json()
    assert len(templates) == 4

    types_returned = {t["template_type"] for t in templates}
    assert types_returned == {"linkedin_referral", "recruiter_cold", "job_application", "follow_up"}


# ---------------------------------------------------------------------------
# Test 4: Guidance template edit roundtrip
# ---------------------------------------------------------------------------

def test_guidance_template_edit_roundtrip(app, client):
    ids = _seed_full_profile(app)
    profile_id = ids["profile_id"]

    # Fetch templates to get an ID
    resp = client.get(f"/api/guidance/templates/{profile_id}")
    assert resp.status_code == 200
    templates = resp.get_json()
    guidance_id = templates[0]["guidance_id"]

    new_text = "My custom edited template text for testing."
    put_resp = client.put(
        f"/api/guidance/template/{guidance_id}",
        json={"template_text": new_text},
    )
    assert put_resp.status_code == 200
    updated = put_resp.get_json()
    assert updated["template_text"] == new_text
    assert updated["last_edited_at"] is not None

    # GET templates again and verify the edit persisted
    get_resp = client.get(f"/api/guidance/templates/{profile_id}")
    assert get_resp.status_code == 200
    fetched = get_resp.get_json()
    edited = next(t for t in fetched if t["guidance_id"] == guidance_id)
    assert edited["template_text"] == new_text


# ---------------------------------------------------------------------------
# Test 5: Market pulse no layoffs message
# ---------------------------------------------------------------------------

def test_market_pulse_no_layoffs_message(app, client):
    with app.app_context():
        role = CareerRole(role_name="Data Analyst Test", min_qual_level="B.Tech")
        _db.session.add(role)
        _db.session.commit()
        role_id = role.role_id

    resp = client.get(f"/api/pulse/{role_id}")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["layoffs"] == []
    assert body["layoff_notice"] is not None
    assert len(body["layoff_notice"]) > 0


# ---------------------------------------------------------------------------
# Test 6: Jobs city filter
# ---------------------------------------------------------------------------

def test_jobs_city_filter(app, client):
    with app.app_context():
        source = JobSource(source_name="TestSource", base_url="https://example.com", is_active=True)
        _db.session.add(source)
        _db.session.flush()

        bengaluru_job = JobListing(
            source_id=source.source_id,
            job_title="Dev",
            company_name="Bengaluru Co",
            city="Bengaluru",
            work_mode="On-site",
            exp_required_min=0,
            qual_requirement="B.Tech",
            source_url="https://example.com/job1",
            verification_label="Unverified",
            retrieved_at=datetime.utcnow(),
        )
        invalid_city_job = JobListing(
            source_id=source.source_id,
            job_title="Dev",
            company_name="Invalid City Co",
            city="InvalidCity",
            work_mode="On-site",
            exp_required_min=0,
            qual_requirement="B.Tech",
            source_url="https://example.com/job2",
            verification_label="Unverified",
            retrieved_at=datetime.utcnow(),
        )
        _db.session.add_all([bengaluru_job, invalid_city_job])
        _db.session.commit()

    resp = client.get("/api/jobs", query_string={"city": "Bengaluru"})
    assert resp.status_code == 200
    body = resp.get_json()
    listings = body["listings"]
    assert len(listings) == 1
    assert listings[0]["city"] == "Bengaluru"
    assert listings[0]["company_name"] == "Bengaluru Co"


# ---------------------------------------------------------------------------
# Test 7: Evidence no fabrication
# ---------------------------------------------------------------------------

def test_evidence_no_fabrication(app, client):
    with app.app_context():
        skill = Skill(skill_name="ObscureSkillWithNoEvidence")
        _db.session.add(skill)
        _db.session.commit()
        skill_id = skill.skill_id

    resp = client.get(f"/api/evidence/skill/{skill_id}")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["evidence"] == []
    assert body["notice"] is not None
    assert len(body["notice"]) > 0
    assert body["analyzed_count"] == 0


# ---------------------------------------------------------------------------
# Test 8: Roadmap task completion
# ---------------------------------------------------------------------------

def test_roadmap_task_completion(app, client):
    with app.app_context():
        # Create role
        role = CareerRole(role_name="TestRole For Roadmap", min_qual_level="B.Tech")
        _db.session.add(role)
        _db.session.flush()

        # Create resume + profile
        resume = Resume(
            original_name="test2.pdf",
            stored_path="/tmp/test2.pdf",
            mime_type="application/pdf",
            file_size_bytes=512,
            raw_text="Roadmap test",
        )
        _db.session.add(resume)
        _db.session.flush()

        profile = CandidateProfile(
            resume_id=resume.resume_id,
            full_name="Roadmap Tester",
            experience_level="Fresher",
            total_exp_months=0,
        )
        _db.session.add(profile)
        _db.session.flush()

        # Create roadmap + task
        roadmap = LearningRoadmap(
            profile_id=profile.profile_id,
            role_id=role.role_id,
        )
        _db.session.add(roadmap)
        _db.session.flush()

        task = RoadmapTask(
            roadmap_id=roadmap.roadmap_id,
            week_number=1,
            task_description="Learn Python fundamentals",
            resource_title="Python Official Tutorial",
            resource_url="https://docs.python.org/3/tutorial/",
            resource_is_free=True,
            is_completed=False,
        )
        _db.session.add(task)
        _db.session.commit()
        task_id = task.task_id

    resp = client.put(f"/api/roadmap/task/{task_id}/complete")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["is_completed"] is True
    assert body["completed_at"] is not None
    assert body["task_id"] == task_id

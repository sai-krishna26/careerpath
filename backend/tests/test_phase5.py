"""
Phase 5 tests — Job market discovery.

Uses pytest + Flask test client with an in-memory SQLite database.
"""
from datetime import datetime, timedelta

import pytest

from backend.app import create_app, db as _db
from backend.app.models import CareerRole, JobListing, JobSource
from backend.app.services.job_aggregator import APPROVED_CITIES, verification_label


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


def _seed_listing(
    app,
    *,
    source_name="Naukri",
    role_name="Frontend Developer",
    city="Bengaluru",
    work_mode="Hybrid",
    exp_required_min=0,
    qual_requirement="B.Tech",
    source_url="https://www.naukri.com/example",
    retrieved_at=None,
    job_title="Frontend Developer",
    company_name="Example Labs",
):
    with app.app_context():
        source = _db.session.query(JobSource).filter_by(source_name=source_name).first()
        if source is None:
            source = JobSource(source_name=source_name, base_url="https://example.com", is_active=True)
            _db.session.add(source)
            _db.session.flush()
        role = _db.session.query(CareerRole).filter_by(role_name=role_name).first()
        if role is None:
            role = CareerRole(role_name=role_name, min_qual_level="B.Tech")
            _db.session.add(role)
            _db.session.flush()
        listing = JobListing(
            source_id=source.source_id,
            role_id=role.role_id,
            job_title=job_title,
            company_name=company_name,
            city=city,
            work_mode=work_mode,
            exp_required_min=exp_required_min,
            exp_required_max=exp_required_min + 1,
            qual_requirement=qual_requirement,
            source_url=source_url,
            verification_label="Unverified",
            retrieved_at=retrieved_at or datetime.utcnow(),
        )
        _db.session.add(listing)
        _db.session.commit()
        return listing.job_id, role.role_id


def test_listings_stay_inside_approved_cities(app, client):
    _seed_listing(app, city="Bengaluru", company_name="Allowed Co")
    _seed_listing(app, city="Delhi", company_name="Other City Co", job_title="Other City Role")

    resp = client.get("/api/jobs")
    assert resp.status_code == 200
    listings = resp.get_json()["listings"]
    assert listings, "Expected the Bengaluru listing to be returned"
    assert all(item["city"] in APPROVED_CITIES for item in listings)
    assert all(item["company_name"] != "Other City Co" for item in listings)


def test_listing_response_is_complete(app, client):
    _seed_listing(app)
    resp = client.get("/api/jobs")
    assert resp.status_code == 200
    listing = resp.get_json()["listings"][0]
    for field in (
        "job_title",
        "company_name",
        "city",
        "work_mode",
        "exp_required_min",
        "qual_requirement",
        "source_name",
        "verification_label",
        "source_url",
    ):
        assert listing[field] is not None
        assert listing[field] != ""


def test_filters_keep_only_matching_listings(app, client):
    _seed_listing(
        app,
        city="Pune",
        work_mode="Remote",
        exp_required_min=0,
        qual_requirement="B.Tech",
        company_name="Match Co",
        job_title="Frontend Developer",
    )
    _seed_listing(
        app,
        city="Pune",
        work_mode="On-site",
        exp_required_min=5,
        qual_requirement="M.Tech",
        company_name="Other Co",
        job_title="Senior Engineer",
    )

    resp = client.get(
        "/api/jobs",
        query_string={
            "city": "Pune",
            "work_mode": "Remote",
            "exp_level": "Fresher",
            "qual_level": "B.Tech",
            "role": "Frontend",
        },
    )
    assert resp.status_code == 200
    listings = resp.get_json()["listings"]
    assert len(listings) == 1
    only = listings[0]
    assert only["city"] == "Pune"
    assert only["work_mode"] == "Remote"
    assert only["exp_required_min"] <= 1
    assert "b.tech" in only["qual_requirement"].lower()
    assert "frontend" in only["job_title"].lower() or "frontend" in (only["role_name"] or "").lower()


def test_verification_label_age_rule():
    now = datetime(2026, 6, 1, 12, 0, 0)
    fresh = now - timedelta(hours=47)
    exact = now - timedelta(hours=48)
    old = now - timedelta(hours=49)

    assert verification_label(old, "https://example.com/job", now) == "Stale"
    assert verification_label(fresh, "https://example.com/job", now) == "Verified"
    assert verification_label(fresh, None, now) == "Unverified"
    assert verification_label(exact, "https://example.com/job", now) == "Verified"
    assert verification_label(None, "https://example.com/job", now) == "Unverified"


def test_unavailable_sources_do_not_invent_listings(client):
    resp = client.get("/api/jobs")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["listings"] == []
    names = {item["source_name"] for item in body["source_status"]}
    assert names == {
        "Naukri",
        "LinkedIn Jobs",
        "Indeed India",
        "Foundit",
        "Internshala",
        "Wellfound",
        "NCS",
    }
    assert all(item["available"] is False for item in body["source_status"])
    assert all("unavailable" in item["message"].lower() for item in body["source_status"])


def test_invalid_city_is_rejected(client):
    resp = client.get("/api/jobs", query_string={"city": "Delhi"})
    assert resp.status_code == 400
    assert "error" in resp.get_json()

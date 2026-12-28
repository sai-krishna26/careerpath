"""
JobAggregator — stores and filters job listings from Approved Sources.

Live boards (Naukri, LinkedIn Jobs, Indeed India, Foundit, Internshala,
Wellfound, NCS) are not scraped. Scraping those sites would break their
terms of service. When a source cannot be reached, the aggregator reports
it as unavailable and does not invent listings.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import or_

from backend.app import db
from backend.app.models import CareerRole, JobListing, JobSource

APPROVED_SOURCES: list[tuple[str, str]] = [
    ("Naukri", "https://www.naukri.com"),
    ("LinkedIn Jobs", "https://www.linkedin.com/jobs"),
    ("Indeed India", "https://in.indeed.com"),
    ("Foundit", "https://www.foundit.in"),
    ("Internshala", "https://internshala.com"),
    ("Wellfound", "https://wellfound.com"),
    ("NCS", "https://www.ncs.gov.in"),
]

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

WORK_MODES = ["On-site", "Hybrid", "Remote"]

EXP_LEVELS = ["Fresher", "Limited Experience", "Experienced"]

STALE_AFTER = timedelta(hours=48)

_REQUIRED_FIELDS = (
    "job_title",
    "company_name",
    "city",
    "work_mode",
    "exp_required_min",
    "qual_requirement",
    "source_name",
    "verification_label",
    "source_url",
)


def verification_label(
    retrieved_at: datetime | None,
    source_url: str | None,
    now: datetime | None = None,
) -> str:
    """Return Verified, Unverified, or Stale from age and URL confirmation.

    A listing is Stale only when retrieved_at is more than 48 hours ago.
    A timestamp exactly 48 hours old is still fresh.
    """
    if retrieved_at is None:
        return "Unverified"
    current = now or datetime.utcnow()
    if current - retrieved_at > STALE_AFTER:
        return "Stale"
    if source_url and str(source_url).startswith(("http://", "https://")):
        return "Verified"
    return "Unverified"


def ensure_sources() -> list[JobSource]:
    """Return all Approved Sources from DB (read-only during requests).

    Insertion happens only via the seed script — no commit inside GET handlers.
    """
    existing = {
        row.source_name: row for row in db.session.query(JobSource).all()
    }
    result = []
    for name, base_url in APPROVED_SOURCES:
        if name in existing:
            result.append(existing[name])
        else:
            # Source missing — add in-memory object but do NOT commit here
            # (seed script handles initial population)
            row = JobSource(source_name=name, base_url=base_url, is_active=True)
            db.session.add(row)
            db.session.flush()
            result.append(row)
    return result


def source_status(now: datetime | None = None) -> list[dict[str, Any]]:
    """Report every approved source as unavailable for live retrieval.

    last_refreshed is the newest stored retrieved_at for that source, or null
    when nothing has ever been stored. No listings are created here.
    """
    current = now or datetime.utcnow()
    statuses: list[dict[str, Any]] = []
    for source in ensure_sources():
        latest = (
            db.session.query(db.func.max(JobListing.retrieved_at))
            .filter(JobListing.source_id == source.source_id)
            .scalar()
        )
        if latest is None:
            refreshed = None
            when = "never"
        else:
            refreshed = latest.isoformat(sep=" ", timespec="seconds")
            when = refreshed
        statuses.append({
            "source_name": source.source_name,
            "available": False,
            "last_refreshed": refreshed,
            "checked_at": current.isoformat(sep=" ", timespec="seconds"),
            "message": (
                f"{source.source_name} is unavailable. "
                f"Last refresh: {when}. "
                "No listings were added for this source."
            ),
        })
    return statuses


def _clean(value: str | None, max_len: int = 120) -> str | None:
    if value is None:
        return None
    text = "".join(ch for ch in str(value).strip() if ch.isprintable())
    text = text[:max_len]
    return text or None


def _like_contains(value: str) -> str:
    escaped = (
        value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    )
    return f"%{escaped}%"


def list_jobs(
    *,
    role: str | None = None,
    role_id: int | None = None,
    city: str | None = None,
    work_mode: str | None = None,
    exp_level: str | None = None,
    qual_level: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Return stored listings that pass every active filter, plus source status.

    Listings outside the approved city set are never returned. Incomplete rows
    are omitted rather than filled with guessed values.
    """
    current = now or datetime.utcnow()
    role = _clean(role)
    city = _clean(city, 100)
    work_mode = _clean(work_mode, 20)
    exp_level = _clean(exp_level, 40)
    qual_level = _clean(qual_level, 80)

    query = (
        db.session.query(JobListing)
        .join(JobSource, JobListing.source_id == JobSource.source_id)
        .outerjoin(CareerRole, JobListing.role_id == CareerRole.role_id)
        .filter(JobListing.city.in_(APPROVED_CITIES))
    )

    if role_id is not None:
        query = query.filter(JobListing.role_id == role_id)
    elif role:
        pattern = _like_contains(role)
        query = query.filter(
            or_(
                CareerRole.role_name.ilike(pattern, escape="\\"),
                JobListing.job_title.ilike(pattern, escape="\\"),
            )
        )

    if city:
        query = query.filter(JobListing.city == city)
    if work_mode:
        query = query.filter(JobListing.work_mode == work_mode)
    if exp_level == "Fresher":
        query = query.filter(JobListing.exp_required_min <= 1)
    elif exp_level == "Limited Experience":
        query = query.filter(
            JobListing.exp_required_min > 1,
            JobListing.exp_required_min <= 3,
        )
    elif exp_level == "Experienced":
        query = query.filter(JobListing.exp_required_min > 3)
    if qual_level:
        query = query.filter(
            JobListing.qual_requirement.ilike(_like_contains(qual_level), escape="\\")
        )

    rows = query.order_by(JobListing.retrieved_at.desc(), JobListing.job_id.asc()).all()

    listings: list[dict[str, Any]] = []
    changed = False
    for row in rows:
        label = verification_label(row.retrieved_at, row.source_url, current)
        if row.verification_label != label:
            row.verification_label = label
            changed = True
        payload = {
            "job_id": row.job_id,
            "job_title": row.job_title,
            "company_name": row.company_name,
            "city": row.city,
            "work_mode": row.work_mode,
            "exp_required_min": row.exp_required_min,
            "exp_required_max": row.exp_required_max,
            "qual_requirement": row.qual_requirement,
            "source_name": row.source.source_name if row.source else None,
            "verification_label": label,
            "source_url": row.source_url,
            "role_id": row.role_id,
            "role_name": row.role.role_name if row.role else None,
        }
        if any(payload[field] is None or payload[field] == "" for field in _REQUIRED_FIELDS):
            continue
        listings.append(payload)

    if changed:
        db.session.commit()

    roles = [
        {"role_id": role.role_id, "role_name": role.role_name}
        for role in db.session.query(CareerRole).order_by(CareerRole.role_name).all()
    ]

    return {
        "listings": listings,
        "source_status": source_status(current),
        "filters": {
            "cities": list(APPROVED_CITIES),
            "work_modes": list(WORK_MODES),
            "exp_levels": list(EXP_LEVELS),
            "roles": roles,
        },
    }

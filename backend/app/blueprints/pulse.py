"""
Market Pulse blueprint — job market pulse data.
Implements: GET /api/pulse/<role_id>
"""
from datetime import date, datetime, timedelta

from flask import Blueprint, jsonify

from backend.app import db
from backend.app.models import CareerRole, JobListing, LayoffAnnouncement

pulse_bp = Blueprint("pulse", __name__, url_prefix="/api/pulse")


@pulse_bp.get("/<int:role_id>")
def get_pulse(role_id: int):
    """Return job market pulse data for the given role.

    - new_postings_24h: job_listings created in last 24 hours for this role
    - active_openings: listings that are not Stale for this role
    - layoffs: announced in the past 90 days
    Returns 404 if role not found.
    """
    role = db.session.get(CareerRole, role_id)
    if role is None:
        return jsonify({"error": "Career role not found."}), 404

    now = datetime.utcnow()
    cutoff_24h = now - timedelta(hours=24)
    cutoff_90d = date.today() - timedelta(days=90)

    new_postings_24h = (
        db.session.query(JobListing)
        .filter(
            JobListing.role_id == role_id,
            JobListing.retrieved_at >= cutoff_24h,
        )
        .count()
    )

    active_openings = (
        db.session.query(JobListing)
        .filter(
            JobListing.role_id == role_id,
            JobListing.verification_label != "Stale",
        )
        .count()
    )

    # Determine last_refresh from most recent retrieved_at for this role
    last_refresh_dt = (
        db.session.query(db.func.max(JobListing.retrieved_at))
        .filter(JobListing.role_id == role_id)
        .scalar()
    )
    last_refresh = last_refresh_dt.isoformat() if last_refresh_dt else None

    layoff_rows = (
        db.session.query(LayoffAnnouncement)
        .filter(LayoffAnnouncement.announced_date >= cutoff_90d)
        .order_by(LayoffAnnouncement.announced_date.desc())
        .all()
    )

    layoffs = [
        {
            "layoff_id": row.layoff_id,
            "company_name": row.company_name,
            "announced_date": row.announced_date.isoformat() if row.announced_date else None,
            "roles_affected": row.roles_affected,
            "scope_desc": row.scope_desc,
            "source_url": row.source_url,
            "confidence": row.confidence,
        }
        for row in layoff_rows
    ]

    layoff_notice = None
    if not layoffs:
        layoff_notice = "No recent layoff announcements are recorded."

    return jsonify(
        {
            "role_id": role_id,
            "role_name": role.role_name,
            "new_postings_24h": new_postings_24h,
            "active_openings": active_openings,
            "last_refresh": last_refresh,
            "layoffs": layoffs,
            "layoff_notice": layoff_notice,
        }
    ), 200

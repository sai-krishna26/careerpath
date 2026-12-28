"""
Jobs blueprint — job market discovery.
Implements: GET /api/jobs, POST /api/jobs/save, DELETE /api/jobs/saved/<job_id>
"""
from datetime import datetime

from flask import Blueprint, jsonify, request

from backend.app import db
from backend.app.models import CandidateProfile, JobListing, SavedJob
from backend.app.services.job_aggregator import (
    APPROVED_CITIES,
    EXP_LEVELS,
    WORK_MODES,
    list_jobs,
)

jobs_bp = Blueprint("jobs", __name__, url_prefix="/api/jobs")


def _optional_int(value):
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


@jobs_bp.get("")
def get_jobs():
    """Return stored listings for the approved cities, plus source availability."""
    role_id = _optional_int(request.args.get("role_id"))
    if request.args.get("role_id") not in (None, "") and role_id is None:
        return jsonify({"error": "role_id must be an integer."}), 400

    city = request.args.get("city")
    if city and city not in APPROVED_CITIES:
        return jsonify({"error": "City is not in the supported location list."}), 400

    work_mode = request.args.get("work_mode")
    if work_mode and work_mode not in WORK_MODES:
        return jsonify({"error": "Work mode must be On-site, Hybrid, or Remote."}), 400

    exp_level = request.args.get("exp_level")
    if exp_level and exp_level not in EXP_LEVELS:
        return jsonify({"error": "Experience level is not recognized."}), 400

    payload = list_jobs(
        role=request.args.get("role"),
        role_id=role_id,
        city=city,
        work_mode=work_mode,
        exp_level=exp_level,
        qual_level=request.args.get("qual_level"),
    )
    return jsonify(payload), 200


@jobs_bp.post("/save")
def save_job():
    """Save a listing for a candidate. Does not apply to the job."""
    data = request.get_json(silent=True) or {}
    profile_id = data.get("profile_id")
    job_id = data.get("job_id")
    if profile_id is None or job_id is None:
        return jsonify({"error": "profile_id and job_id are required."}), 400

    profile = db.session.get(CandidateProfile, profile_id)
    if profile is None:
        return jsonify({"error": "Profile not found."}), 404
    job = db.session.get(JobListing, job_id)
    if job is None:
        return jsonify({"error": "Job listing not found."}), 404

    existing = (
        db.session.query(SavedJob)
        .filter_by(profile_id=profile_id, job_id=job_id)
        .first()
    )
    if existing is None:
        db.session.add(SavedJob(profile_id=profile_id, job_id=job_id, saved_at=datetime.utcnow()))
        db.session.commit()

    return jsonify({"message": "Job saved.", "profile_id": profile_id, "job_id": job_id}), 200


@jobs_bp.delete("/saved/<int:job_id>")
def delete_saved_job(job_id: int):
    """Remove a saved listing for a candidate."""
    profile_id = _optional_int(request.args.get("profile_id"))
    if profile_id is None:
        return jsonify({"error": "profile_id is required."}), 400

    saved = (
        db.session.query(SavedJob)
        .filter_by(profile_id=profile_id, job_id=job_id)
        .first()
    )
    if saved is None:
        return jsonify({"error": "Saved job not found."}), 404

    db.session.delete(saved)
    db.session.commit()
    return jsonify({"message": "Saved job removed.", "job_id": job_id}), 200

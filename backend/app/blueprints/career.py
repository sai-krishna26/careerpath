"""
Career blueprint — career path recommendations.
Implements:
  GET  /api/career/recommendations/<profile_id>
  POST /api/career/select
"""
from datetime import datetime

from flask import Blueprint, jsonify, request

from backend.app import db
from backend.app.models import CareerRecommendation, CareerRole, CandidateProfile
from backend.app.services.career_recommender import CareerRecommender

career_bp = Blueprint("career", __name__, url_prefix="/api/career")

DISCLAIMER = (
    "Scores represent skill alignment only and are not hiring predictions."
)


@career_bp.get("/recommendations/<int:profile_id>")
def get_recommendations(profile_id: int):
    """Compute and return 3–5 career path recommendations for a candidate profile."""
    profile = db.session.get(CandidateProfile, profile_id)
    if profile is None:
        return jsonify({"error": "Profile not found."}), 404

    recommendations = CareerRecommender.compute_recommendations(profile_id)

    return jsonify({
        "recommendations": recommendations,
        "disclaimer": DISCLAIMER,
    }), 200


@career_bp.post("/select")
def select_career():
    """Mark a recommended career role as selected by the candidate."""
    data = request.get_json(silent=True) or {}
    profile_id = data.get("profile_id")
    role_id = data.get("role_id")

    if profile_id is None or role_id is None:
        return jsonify({"error": "profile_id and role_id are required."}), 400

    profile = db.session.get(CandidateProfile, profile_id)
    if profile is None:
        return jsonify({"error": "Profile not found."}), 404

    role = db.session.get(CareerRole, role_id)
    if role is None:
        return jsonify({"error": "Role not found."}), 404

    # Find the matching recommendation row
    rec = db.session.query(CareerRecommendation).filter_by(
        profile_id=profile_id, role_id=role_id
    ).first()

    if rec is None:
        # Role was not in the computed recommendations — create a manual selection row
        rec = CareerRecommendation(
            profile_id=profile_id,
            role_id=role_id,
            rank_order=99,
            alignment_pct=0,
            reason_text="Manually selected by candidate.",
            selected_at=datetime.utcnow(),
        )
        db.session.add(rec)
    else:
        rec.selected_at = datetime.utcnow()

    db.session.commit()

    return jsonify({
        "message": "Role selected.",
        "role_id": role_id,
        "profile_id": profile_id,
    }), 200

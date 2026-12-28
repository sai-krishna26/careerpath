"""
Match blueprint — resume-to-role alignment engine.
Implements: GET /api/match/<profile_id>/<role_id>
"""
from flask import Blueprint, jsonify

from backend.app import db
from backend.app.models import CandidateProfile, CareerRole
from backend.app.services.match_engine import MatchEngine

match_bp = Blueprint("match", __name__, url_prefix="/api/match")

DISCLAIMER = (
    "This score represents skill alignment only and is not a hiring prediction."
)

SCORING_WEIGHTS = {
    "required": 60,
    "preferred": 20,
    "projects": 15,
    "education": 5,
}


@match_bp.get("/<int:profile_id>/<int:role_id>")
def get_match(profile_id: int, role_id: int):
    """Compute and return the weighted alignment score for a profile/role pair."""
    profile = db.session.get(CandidateProfile, profile_id)
    if profile is None:
        return jsonify({"error": "Profile not found."}), 404

    role = db.session.get(CareerRole, role_id)
    if role is None:
        return jsonify({"error": "Role not found."}), 404

    result = MatchEngine.compute_match(profile_id, role_id)

    result["role_name"] = role.role_name
    result["scoring_weights"] = SCORING_WEIGHTS
    result["roadmap_link"] = "/roadmap"
    result["disclaimer"] = DISCLAIMER

    return jsonify(result), 200

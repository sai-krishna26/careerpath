"""
Roadmap blueprint — personalized skill development roadmap.
Implements: GET /api/roadmap/<profile_id>/<role_id>, PUT /api/roadmap/task/<task_id>/complete
"""
from datetime import datetime

from flask import Blueprint, jsonify

from backend.app import db
from backend.app.models import CandidateProfile, CareerRole, RoadmapTask
from backend.app.services.roadmap_builder import RoadmapBuilder

roadmap_bp = Blueprint("roadmap", __name__, url_prefix="/api/roadmap")


@roadmap_bp.get("/<int:profile_id>/<int:role_id>")
def get_roadmap(profile_id: int, role_id: int):
    """Return a dependency-ordered roadmap with weekly plan.

    Returns 404 if profile or role not found.
    """
    profile = db.session.get(CandidateProfile, profile_id)
    if profile is None:
        return jsonify({"error": "Profile not found."}), 404

    role = db.session.get(CareerRole, role_id)
    if role is None:
        return jsonify({"error": "Career role not found."}), 404

    roadmap = RoadmapBuilder.build_roadmap(profile_id, role_id)
    return jsonify(roadmap), 200


@roadmap_bp.put("/task/<int:task_id>/complete")
def complete_task(task_id: int):
    """Mark a roadmap task as complete.

    Returns 404 if task not found.
    """
    task = db.session.get(RoadmapTask, task_id)
    if task is None:
        return jsonify({"error": "Roadmap task not found."}), 404

    task.is_completed = True
    task.completed_at = datetime.utcnow()
    db.session.commit()

    return jsonify(
        {
            "task_id": task.task_id,
            "is_completed": task.is_completed,
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
            "week_number": task.week_number,
            "task_description": task.task_description,
            "resource_title": task.resource_title,
            "resource_url": task.resource_url,
        }
    ), 200

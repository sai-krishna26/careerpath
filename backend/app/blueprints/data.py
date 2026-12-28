"""
Data privacy blueprint — full candidate data deletion.
Implements: DELETE /api/data/<profile_id>
"""
import os

from flask import Blueprint, jsonify, request

from backend.app import db
from backend.app.models import (
    ApplicationGuidance,
    CandidateProfile,
    CandidateSkill,
    CareerRecommendation,
    LearningRoadmap,
    Qualification,
    Resume,
    ResumeMatchResult,
    RoadmapTask,
    SavedJob,
    SkillMatchDetail,
)

data_bp = Blueprint("data", __name__, url_prefix="/api/data")

CONFIRMATION_TOKEN = "DELETE_MY_DATA"


@data_bp.delete("/<int:profile_id>")
def delete_data(profile_id: int):
    """Permanently delete all data for a candidate.

    Requires {"confirmation_token": "DELETE_MY_DATA"} in the request body.
    Returns 400 if token is missing or wrong, 404 if profile not found.
    On DB error: rolls back and returns 500.
    """
    body = request.get_json(silent=True) or {}
    token = body.get("confirmation_token")
    if token != CONFIRMATION_TOKEN:
        return jsonify({"error": "Invalid or missing confirmation token."}), 400

    profile = db.session.get(CandidateProfile, profile_id)
    if profile is None:
        return jsonify({"error": "Profile not found."}), 404

    try:
        resume_id = profile.resume_id

        # 1. Saved jobs
        db.session.query(SavedJob).filter_by(profile_id=profile_id).delete()

        # 2. Application guidance
        db.session.query(ApplicationGuidance).filter_by(profile_id=profile_id).delete()

        # 3. Roadmap tasks (via roadmaps)
        roadmap_ids = [
            row.roadmap_id
            for row in db.session.query(LearningRoadmap).filter_by(profile_id=profile_id).all()
        ]
        if roadmap_ids:
            db.session.query(RoadmapTask).filter(
                RoadmapTask.roadmap_id.in_(roadmap_ids)
            ).delete(synchronize_session=False)

        # 4. Learning roadmaps
        db.session.query(LearningRoadmap).filter_by(profile_id=profile_id).delete()

        # 5. Skill match details (via match results)
        match_ids = [
            row.match_id
            for row in db.session.query(ResumeMatchResult).filter_by(profile_id=profile_id).all()
        ]
        if match_ids:
            db.session.query(SkillMatchDetail).filter(
                SkillMatchDetail.match_id.in_(match_ids)
            ).delete(synchronize_session=False)

        # 6. Resume match results
        db.session.query(ResumeMatchResult).filter_by(profile_id=profile_id).delete()

        # 7. Career recommendations
        db.session.query(CareerRecommendation).filter_by(profile_id=profile_id).delete()

        # 8. Candidate skills
        db.session.query(CandidateSkill).filter_by(profile_id=profile_id).delete()

        # 9. Qualifications
        db.session.query(Qualification).filter_by(profile_id=profile_id).delete()

        # 10. Candidate profile
        db.session.delete(profile)
        db.session.flush()

        # 11. Resume (and stored file)
        resume = db.session.get(Resume, resume_id)
        if resume is not None:
            # Delete the file from disk if it exists
            try:
                if resume.stored_path and os.path.exists(resume.stored_path):
                    os.remove(resume.stored_path)
            except FileNotFoundError:
                pass
            db.session.delete(resume)

        db.session.commit()
        return jsonify({"message": "All your data has been permanently deleted."}), 200

    except Exception as exc:
        db.session.rollback()
        return jsonify({"error": "Deletion failed. Your data has been retained."}), 500

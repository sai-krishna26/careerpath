"""
Evidence blueprint — job description research evidence cards.
Implements: GET /api/evidence/skill/<skill_id>
"""
from flask import Blueprint, jsonify

from backend.app import db
from backend.app.models import JobResearchEvidence, Skill

evidence_bp = Blueprint("evidence", __name__, url_prefix="/api/evidence")


@evidence_bp.get("/skill/<int:skill_id>")
def get_evidence(skill_id: int):
    """Return job description evidence cards for the given skill.

    Returns 404 if the skill does not exist. Never fabricates evidence;
    returns an empty list with a notice message when no rows exist.
    """
    skill = db.session.get(Skill, skill_id)
    if skill is None:
        return jsonify({"error": "Skill not found."}), 404

    rows = (
        db.session.query(JobResearchEvidence)
        .filter_by(skill_id=skill_id)
        .order_by(JobResearchEvidence.evidence_id.asc())
        .all()
    )

    evidence = [
        {
            "evidence_id": row.evidence_id,
            "company_name": row.company_name,
            "job_title": row.job_title,
            "city": row.city,
            "exp_requirement": row.exp_requirement,
            "exact_skill_text": row.exact_skill_text,
            "importance": row.importance,
            "source_url": row.source_url,
            "collected_at": row.collected_at.isoformat() if row.collected_at else None,
        }
        for row in rows
    ]

    notice = None
    if not evidence:
        notice = "No job description evidence currently available for this skill."

    return jsonify(
        {
            "skill_id": skill_id,
            "skill_name": skill.skill_name,
            "analyzed_count": len(rows),
            "evidence": evidence,
            "notice": notice,
        }
    ), 200

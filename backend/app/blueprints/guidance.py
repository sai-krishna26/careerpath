"""
Guidance blueprint — job application and recruiter outreach templates.
Implements: GET /api/guidance/templates/<profile_id>, PUT /api/guidance/template/<template_id>
"""
from datetime import datetime

from flask import Blueprint, jsonify, request

from backend.app import db
from backend.app.models import ApplicationGuidance, CareerRecommendation, CandidateProfile
from backend.app.utils.validators import sanitize_string

guidance_bp = Blueprint("guidance", __name__, url_prefix="/api/guidance")

TEMPLATE_TYPES = ["linkedin_referral", "recruiter_cold", "job_application", "follow_up"]


def _build_templates(candidate_name: str, target_role: str, skills_text: str) -> dict[str, str]:
    """Generate the 4 application templates with substituted placeholders."""
    return {
        "linkedin_referral": (
            f"Hi [Name],\n\nI came across your profile and noticed you work at [Company]. "
            f"I'm {candidate_name}, a [ExperienceLevel] candidate with skills in {skills_text}.\n\n"
            f"I'm very interested in {target_role} opportunities at your company. "
            f"Would you be open to a brief chat or referring me for any open positions?\n\n"
            f"Thank you for your time!\n{candidate_name}"
        ),
        "recruiter_cold": (
            f"Hi [RecruiterName],\n\nI'm {candidate_name}, actively looking for {target_role} positions. "
            f"I have experience with {skills_text} and am excited about opportunities in this field.\n\n"
            f"Could you let me know if there are any suitable openings?\n\n"
            f"Best regards,\n{candidate_name}"
        ),
        "job_application": (
            f"Dear Hiring Manager,\n\nI am writing to apply for the {target_role} position. "
            f"I am {candidate_name}, a motivated candidate with strong skills in {skills_text}.\n\n"
            f"I am confident that my background makes me a strong fit for this role. "
            f"I would love the opportunity to discuss how I can contribute to your team.\n\n"
            f"Sincerely,\n{candidate_name}"
        ),
        "follow_up": (
            f"Hi [Name],\n\nI wanted to follow up on my application for the {target_role} position "
            f"I submitted recently. I remain very enthusiastic about this opportunity and would "
            f"welcome any updates on my application status.\n\n"
            f"Thank you for your consideration.\n{candidate_name}"
        ),
    }


@guidance_bp.get("/templates/<int:profile_id>")
def get_templates(profile_id: int):
    """Return 4 pre-populated application templates for the candidate.

    If templates already exist in application_guidance, return saved versions.
    Otherwise generate 4 templates, store them, and return them.
    Returns 404 if profile not found.
    """
    profile = db.session.get(CandidateProfile, profile_id)
    if profile is None:
        return jsonify({"error": "Profile not found."}), 404

    existing = (
        db.session.query(ApplicationGuidance)
        .filter_by(profile_id=profile_id)
        .order_by(ApplicationGuidance.guidance_id.asc())
        .all()
    )

    if len(existing) >= len(TEMPLATE_TYPES):
        # Return the saved templates
        return jsonify(
            [
                {
                    "guidance_id": g.guidance_id,
                    "template_type": g.template_type,
                    "template_text": g.template_text,
                    "last_edited_at": g.last_edited_at.isoformat() if g.last_edited_at else None,
                }
                for g in existing
            ]
        ), 200

    # Determine candidate name
    candidate_name = profile.full_name or "Candidate"

    # Determine target role from latest selected career_recommendation
    selected_rec = (
        db.session.query(CareerRecommendation)
        .filter(
            CareerRecommendation.profile_id == profile_id,
            CareerRecommendation.selected_at.isnot(None),
        )
        .order_by(CareerRecommendation.selected_at.desc())
        .first()
    )
    if selected_rec is None:
        # Fall back to top recommendation by rank
        selected_rec = (
            db.session.query(CareerRecommendation)
            .filter_by(profile_id=profile_id)
            .order_by(CareerRecommendation.rank_order.asc())
            .first()
        )

    target_role = "Software Engineer"
    if selected_rec and selected_rec.role:
        target_role = selected_rec.role.role_name

    # Build skills text from first 2 candidate skills
    skill_names = [
        cs.skill.skill_name
        for cs in profile.candidate_skills[:2]
        if cs.skill is not None
    ]
    skills_text = ", ".join(skill_names) if skill_names else "various technical skills"

    templates = _build_templates(candidate_name, target_role, skills_text)

    # Remove any partial existing templates to regenerate all 4
    for g in existing:
        db.session.delete(g)
    db.session.flush()

    result = []
    for template_type in TEMPLATE_TYPES:
        guidance = ApplicationGuidance(
            profile_id=profile_id,
            template_type=template_type,
            template_text=templates[template_type],
            last_edited_at=None,
        )
        db.session.add(guidance)
        db.session.flush()
        result.append(
            {
                "guidance_id": guidance.guidance_id,
                "template_type": guidance.template_type,
                "template_text": guidance.template_text,
                "last_edited_at": None,
            }
        )

    db.session.commit()
    return jsonify(result), 200


@guidance_bp.put("/template/<int:template_id>")
def update_template(template_id: int):
    """Persist a candidate-edited template.

    Returns 404 if not found, 400 if template_text missing.
    """
    guidance = db.session.get(ApplicationGuidance, template_id)
    if guidance is None:
        return jsonify({"error": "Template not found."}), 404

    data = request.get_json(silent=True) or {}
    if "template_text" not in data:
        return jsonify({"error": "template_text is required."}), 400

    guidance.template_text = sanitize_string(data["template_text"], max_length=5000)
    guidance.last_edited_at = datetime.utcnow()
    db.session.commit()

    return jsonify(
        {
            "guidance_id": guidance.guidance_id,
            "template_type": guidance.template_type,
            "template_text": guidance.template_text,
            "last_edited_at": guidance.last_edited_at.isoformat() if guidance.last_edited_at else None,
        }
    ), 200

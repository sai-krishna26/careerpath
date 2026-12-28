"""
Profile blueprint — handles profile extraction and candidate corrections.
Implements: POST /api/profile/extract, GET /api/profile/<profile_id>, PUT /api/profile/<profile_id>
"""
from flask import Blueprint, jsonify, request

from backend.app import db
from backend.app.models import CandidateProfile, CandidateSkill, Qualification, Resume, Skill
from backend.app.services.profile_extractor import ProfileExtractor, classify_experience_level
from backend.app.utils.validators import sanitize_string

profile_bp = Blueprint("profile", __name__, url_prefix="/api/profile")

VALID_EXPERIENCE_LEVELS = {"Fresher", "Limited Experience", "Experienced"}

UPDATABLE_FIELDS = {
    "full_name", "email", "phone", "location", "experience_level", "total_exp_months"
}


def _profile_to_dict(profile: CandidateProfile) -> dict:
    """Serialize a CandidateProfile to the standard response shape."""
    qualifications = [
        {
            "qual_id": q.qual_id,
            "degree": q.degree,
            "field_of_study": q.field_of_study,
            "institution": q.institution,
            "graduation_year": q.graduation_year,
            "is_highest": q.is_highest,
        }
        for q in profile.qualifications
    ]

    skills = [
        {
            "skill_id": cs.skill.skill_id,
            "skill_name": cs.skill.skill_name,
            "source": cs.source,
        }
        for cs in profile.candidate_skills
    ]

    return {
        "profile_id": profile.profile_id,
        "resume_id": profile.resume_id,
        "full_name": profile.full_name,
        "email": profile.email,
        "phone": profile.phone,
        "location": profile.location,
        "experience_level": profile.experience_level,
        "total_exp_months": profile.total_exp_months,
        "qualifications": qualifications,
        "skills": skills,
    }


@profile_bp.post("/extract")
def extract_profile():
    """Extract a structured profile from the raw_text of a stored resume."""
    data = request.get_json(silent=True) or {}
    resume_id = data.get("resume_id")

    if resume_id is None:
        return jsonify({"error": "resume_id is required."}), 400

    resume = db.session.get(Resume, resume_id)
    if resume is None:
        return jsonify({"error": "Resume not found."}), 404

    if not resume.raw_text:
        return jsonify({"error": "Resume has no extracted text. Upload may have failed."}), 400

    extracted = ProfileExtractor.extract(resume.raw_text)

    total_exp = extracted.get("total_exp_months") or 0
    exp_level = classify_experience_level(total_exp)

    # Insert candidate profile
    profile = CandidateProfile(
        resume_id=resume_id,
        full_name=extracted.get("full_name"),
        email=extracted.get("email"),
        phone=extracted.get("phone"),
        location=extracted.get("location"),
        experience_level=exp_level,
        total_exp_months=total_exp,
    )
    db.session.add(profile)
    db.session.flush()  # get profile_id

    # Insert qualification
    degree = extracted.get("highest_qualification")
    if degree:
        qual = Qualification(
            profile_id=profile.profile_id,
            degree=degree,
            field_of_study=extracted.get("field_of_study"),
            graduation_year=extracted.get("graduation_year"),
            is_highest=True,
        )
        db.session.add(qual)

    # Insert skills (upsert by skill_name)
    raw_skills = extracted.get("skills") or []
    for skill_name in raw_skills:
        skill_name = skill_name.strip()
        if not skill_name:
            continue
        # get_or_create Skill
        skill = db.session.query(Skill).filter(
            db.func.lower(Skill.skill_name) == skill_name.lower()
        ).first()
        if skill is None:
            skill = Skill(skill_name=skill_name)
            db.session.add(skill)
            db.session.flush()

        candidate_skill = CandidateSkill(
            profile_id=profile.profile_id,
            skill_id=skill.skill_id,
            source="extracted",
        )
        db.session.add(candidate_skill)

    db.session.commit()
    # Reload relationships
    db.session.refresh(profile)

    return jsonify(_profile_to_dict(profile)), 201


@profile_bp.get("/<int:profile_id>")
def get_profile(profile_id: int):
    """Return all candidate profile fields plus qualifications and skills lists."""
    profile = db.session.get(CandidateProfile, profile_id)
    if profile is None:
        return jsonify({"error": "Profile not found."}), 404

    return jsonify(_profile_to_dict(profile)), 200


@profile_bp.put("/<int:profile_id>")
def update_profile(profile_id: int):
    """Update any subset of the updatable profile fields; return the updated profile."""
    profile = db.session.get(CandidateProfile, profile_id)
    if profile is None:
        return jsonify({"error": "Profile not found."}), 404

    data = request.get_json(silent=True) or {}

    for field, value in data.items():
        if field not in UPDATABLE_FIELDS:
            continue  # ignore unknown or non-updatable fields
        if field == "experience_level" and value not in VALID_EXPERIENCE_LEVELS:
            return jsonify({"error": f"Invalid experience_level '{value}'."}), 400
        # Sanitize string inputs
        if isinstance(value, str) and field != "experience_level":
            value = sanitize_string(value)
        setattr(profile, field, value)

    db.session.commit()
    db.session.refresh(profile)

    return jsonify(_profile_to_dict(profile)), 200

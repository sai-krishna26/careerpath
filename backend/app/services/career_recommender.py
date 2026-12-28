"""
CareerRecommender — bias-free career path scoring based on skills and qualifications.

Scoring uses ONLY:
  - candidate skills (matched against role required/preferred skills)
  - highest qualification
  - project descriptions (keyword match against skill names)

No personal attributes (name, email, phone, location, age) are used.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from backend.app import db
from backend.app.models import (
    CareerRecommendation,
    CareerRole,
    CandidateProfile,
    CandidateSkill,
    Qualification,
    RoleSkill,
)


class CareerRecommender:
    """Score every career role against a candidate profile and return 3–5 recommendations."""

    @staticmethod
    def compute_recommendations(profile_id: int) -> list[dict[str, Any]]:
        """
        Score every career_role in the DB against the candidate profile.
        Return 3–5 recommendations sorted descending by alignment_pct.

        alignment_pct formula:
          skill_overlap = matched_required / total_required   (0 if no required skills)
          pref_overlap  = matched_preferred / total_preferred (0 if none)
          alignment_pct = round(0.70 * skill_overlap * 100 + 0.30 * pref_overlap * 100, 2)

        Returns list of dicts with keys:
          role_id, role_name, rank_order, alignment_pct, reason_text
        """
        profile: CandidateProfile | None = db.session.get(CandidateProfile, profile_id)
        if profile is None:
            return []

        # Collect candidate skill names (lower-cased for case-insensitive matching)
        candidate_skill_names: set[str] = {
            cs.skill.skill_name.lower()
            for cs in profile.candidate_skills
            if cs.skill is not None
        }

        # Collect keywords from project descriptions for keyword matching
        project_keywords: set[str] = set()
        try:
            from backend.app.models import Resume
            resume = db.session.get(Resume, profile.resume_id)
            if resume and resume.raw_text:
                from backend.app.services.profile_extractor import ProfileExtractor
                extracted = ProfileExtractor.extract(resume.raw_text)
                projects = extracted.get("projects") or []
                for proj in projects:
                    desc = proj.get("description") or ""
                    title = proj.get("title") or ""
                    combined = (desc + " " + title).lower()
                    # tokenize by whitespace and punctuation
                    import re
                    tokens = set(re.split(r"[\s,\.;:/()\[\]]+", combined))
                    project_keywords.update(tokens)
        except Exception:
            pass  # project keyword extraction is best-effort

        # Get highest qualification label for fallback reason text
        highest_qual = CareerRecommender._get_highest_qual_label(profile)

        # Score every role
        all_roles: list[CareerRole] = db.session.query(CareerRole).all()
        scored: list[dict[str, Any]] = []

        for role in all_roles:
            required_skills: list[str] = []
            preferred_skills: list[str] = []
            for rs in role.role_skills:
                if rs.skill is None:
                    continue
                name_lower = rs.skill.skill_name.lower()
                if rs.importance == "required":
                    required_skills.append(name_lower)
                else:
                    preferred_skills.append(name_lower)

            total_required = len(required_skills)
            total_preferred = len(preferred_skills)

            # Candidate skill match + project keyword match
            matched_required = sum(
                1 for s in required_skills
                if s in candidate_skill_names or CareerRecommender._keyword_in_projects(s, project_keywords)
            )
            matched_preferred = sum(
                1 for s in preferred_skills
                if s in candidate_skill_names or CareerRecommender._keyword_in_projects(s, project_keywords)
            )

            skill_overlap = matched_required / total_required if total_required > 0 else 0.0
            pref_overlap = matched_preferred / total_preferred if total_preferred > 0 else 0.0

            alignment_pct = round(
                0.70 * skill_overlap * 100 + 0.30 * pref_overlap * 100, 2
            )

            # Build reason text — always non-empty
            matched_req_names = [
                s for s in required_skills
                if s in candidate_skill_names or CareerRecommender._keyword_in_projects(s, project_keywords)
            ]
            matched_pref_names = [
                s for s in preferred_skills
                if s in candidate_skill_names or CareerRecommender._keyword_in_projects(s, project_keywords)
            ]

            top_skills = (matched_req_names + matched_pref_names)[:3]
            if top_skills:
                # Capitalise for display
                display_skills = ", ".join(s.title() for s in top_skills)
                reason_text = (
                    f"Your skills in {display_skills} align with this role's requirements."
                )
            else:
                reason_text = (
                    f"This role aligns with your {highest_qual} background."
                )

            scored.append({
                "role_id": role.role_id,
                "role_name": role.role_name,
                "alignment_pct": alignment_pct,
                "reason_text": reason_text,
            })

        # Sort: descending alignment_pct, then ascending role_name as tiebreaker
        scored.sort(key=lambda x: (-x["alignment_pct"], x["role_name"]))

        # Return 3–5 recommendations
        # Always include at minimum the top 3 even if score is 0
        recommendations = scored[:5]
        if len(recommendations) < 3:
            recommendations = scored[:3]  # pad with zero-score roles if needed

        # Assign rank_order
        for i, rec in enumerate(recommendations, start=1):
            rec["rank_order"] = i

        # Persist (upsert): delete existing recs for this profile, insert fresh
        db.session.query(CareerRecommendation).filter_by(profile_id=profile_id).delete()
        for rec in recommendations:
            cr = CareerRecommendation(
                profile_id=profile_id,
                role_id=rec["role_id"],
                rank_order=rec["rank_order"],
                alignment_pct=rec["alignment_pct"],
                reason_text=rec["reason_text"],
            )
            db.session.add(cr)
        db.session.commit()

        return recommendations

    # ------------------------------------------------------------------ #
    # Helpers                                                              #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _keyword_in_projects(skill_lower: str, project_keywords: set[str]) -> bool:
        """Check if a skill name (or any of its tokens) appears in project keywords."""
        import re
        skill_tokens = set(re.split(r"[\s,\.;:/()\[\]]+", skill_lower)) - {""}
        return bool(skill_tokens & project_keywords)

    @staticmethod
    def _get_highest_qual_label(profile: CandidateProfile) -> str:
        """Return a human-readable qualification label for fallback reason text."""
        highest: Qualification | None = next(
            (q for q in profile.qualifications if q.is_highest), None
        )
        if highest is None and profile.qualifications:
            highest = profile.qualifications[0]
        if highest and highest.degree:
            return highest.degree
        return "academic"

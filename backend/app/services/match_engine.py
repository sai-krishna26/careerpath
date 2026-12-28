"""
MatchEngine — bias-free resume-to-role alignment scorer.

Scoring uses ONLY:
  - candidate skills (extracted skill names)
  - project descriptions / titles
  - qualifications (highest degree)
  - certifications
  - years of experience

No personal attributes (name, email, phone, location, age) are used.
"""
from __future__ import annotations

import re
from typing import Any

from backend.app import db
from backend.app.models import (
    CandidateProfile,
    CareerRole,
    Qualification,
    ResumeMatchResult,
    RoleSkill,
    Skill,
    SkillMatchDetail,
)

# ---------------------------------------------------------------------------
# Degree rank table (higher rank = higher qualification)
# ---------------------------------------------------------------------------

DEGREE_RANK: dict[str, int] = {
    "No Degree": 0,
    "Diploma": 1,
    "B.A.": 2,
    "B.Com": 2,
    "B.Sc": 2,
    "BCA": 2,
    "B.Tech": 3,
    "B.E.": 3,
    "B.Arch": 3,
    "MBA": 4,
    "M.Sc": 4,
    "M.A.": 4,
    "MCA": 4,
    "M.Com": 4,
    "M.Tech": 5,
    "M.E.": 5,
    "Ph.D": 6,
    "PhD": 6,
}

# ---------------------------------------------------------------------------
# Scoring weights
# ---------------------------------------------------------------------------

WEIGHTS = {
    "required": 0.60,
    "preferred": 0.20,
    "projects": 0.15,
    "education": 0.05,
}


class MatchEngine:
    """Compute weighted alignment between a candidate profile and a career role."""

    # ---------------------------------------------------------------------- #
    # Public API                                                               #
    # ---------------------------------------------------------------------- #

    @staticmethod
    def compute_match(profile_id: int, role_id: int) -> dict[str, Any]:
        """
        Compute the weighted alignment score and persist the result.

        Returns a dict with:
          profile_id, role_id, overall_score,
          req_skills_score, pref_skills_score, project_score, education_score,
          education_classification,
          skill_details: list of {skill_id, skill_name, match_type, importance}
          missing_skills: list of {skill_id, skill_name, importance}
        """
        profile: CandidateProfile | None = db.session.get(CandidateProfile, profile_id)
        role: CareerRole | None = db.session.get(CareerRole, role_id)

        if profile is None or role is None:
            raise ValueError(f"Profile {profile_id} or Role {role_id} not found.")

        # --- Candidate skill names (lower-cased for comparison) ---
        candidate_skill_names: set[str] = {
            cs.skill.skill_name.lower()
            for cs in profile.candidate_skills
            if cs.skill is not None
        }

        # --- Project text (titles + descriptions) for keyword coverage ---
        projects = MatchEngine._get_projects(profile)
        project_text: str = MatchEngine._project_text_from(projects)

        # --- Role skills split by importance ---
        required_role_skills: list[RoleSkill] = []
        preferred_role_skills: list[RoleSkill] = []
        for rs in role.role_skills:
            if rs.skill is None:
                continue
            if rs.importance == "required":
                required_role_skills.append(rs)
            else:
                preferred_role_skills.append(rs)

        # --- Classify each role skill (pairwise disjoint, union == all role skills) ---
        skill_details: list[dict] = []

        # We iterate all role skills once and classify them into exactly one bucket.
        def _classify(skill_name: str) -> str:
            """Return 'Exact Match', 'Related Match', or 'Missing'."""
            lower = skill_name.lower()
            # 1. Exact (case-insensitive) match
            if lower in candidate_skill_names:
                return "Exact Match"
            # 2. Related match — partial token overlap between skill name and any candidate skill name
            skill_tokens = set(re.split(r"[\s,\.;:/()\[\]]+", lower)) - {""}
            for cand_skill in candidate_skill_names:
                cand_tokens = set(re.split(r"[\s,\.;:/()\[\]]+", cand_skill)) - {""}
                if skill_tokens & cand_tokens:
                    return "Related Match"
            # 3. Missing
            return "Missing"

        for rs in required_role_skills:
            match_type = _classify(rs.skill.skill_name)
            skill_details.append({
                "skill_id": rs.skill.skill_id,
                "skill_name": rs.skill.skill_name,
                "match_type": match_type,
                "importance": "required",
            })

        for rs in preferred_role_skills:
            match_type = _classify(rs.skill.skill_name)
            skill_details.append({
                "skill_id": rs.skill.skill_id,
                "skill_name": rs.skill.skill_name,
                "match_type": match_type,
                "importance": "preferred",
            })

        # --- s_req: required skill match fraction ---
        total_required = len(required_role_skills)
        matched_required = sum(
            1 for d in skill_details
            if d["importance"] == "required" and d["match_type"] in ("Exact Match", "Related Match")
        )
        s_req = (matched_required / total_required * 100) if total_required > 0 else 0.0

        # --- s_pref: preferred skill match fraction ---
        total_preferred = len(preferred_role_skills)
        matched_preferred = sum(
            1 for d in skill_details
            if d["importance"] == "preferred" and d["match_type"] in ("Exact Match", "Related Match")
        )
        s_pref = (matched_preferred / total_preferred * 100) if total_preferred > 0 else 0.0

        # --- s_proj: fraction of required skills mentioned in project text ---
        s_proj = MatchEngine._compute_project_score(
            required_role_skills, project_text
        )
        project_evidence = MatchEngine._match_project_evidence(
            required_role_skills, projects
        )

        # --- s_edu: education alignment ---
        edu_class, s_edu = MatchEngine._classify_education(profile, role)

        # --- overall score ---
        overall_score = round(
            WEIGHTS["required"] * s_req
            + WEIGHTS["preferred"] * s_pref
            + WEIGHTS["projects"] * s_proj
            + WEIGHTS["education"] * s_edu,
            2,
        )

        # --- Persist (upsert): delete existing result for this profile+role, then insert fresh ---
        existing_results = (
            db.session.query(ResumeMatchResult)
            .filter_by(profile_id=profile_id, role_id=role_id)
            .all()
        )
        for existing in existing_results:
            # Cascade delete via ORM relationship (SkillMatchDetail rows deleted too)
            db.session.delete(existing)
        db.session.flush()

        match_result = ResumeMatchResult(
            profile_id=profile_id,
            role_id=role_id,
            overall_score=overall_score,
            req_skills_score=round(s_req, 2),
            pref_skills_score=round(s_pref, 2),
            project_score=round(s_proj, 2),
            education_score=round(s_edu, 2),
        )
        db.session.add(match_result)
        db.session.flush()  # get match_id

        for detail in skill_details:
            smd = SkillMatchDetail(
                match_id=match_result.match_id,
                skill_id=detail["skill_id"],
                match_type=detail["match_type"],
                importance=detail["importance"],
            )
            db.session.add(smd)

        db.session.commit()

        # --- Build missing skills list ---
        missing_skills = [
            {
                "skill_id": d["skill_id"],
                "skill_name": d["skill_name"],
                "importance": d["importance"],
            }
            for d in skill_details
            if d["match_type"] == "Missing"
        ]

        return {
            "profile_id": profile_id,
            "role_id": role_id,
            "overall_score": float(overall_score),
            "req_skills_score": round(s_req, 2),
            "pref_skills_score": round(s_pref, 2),
            "project_score": round(s_proj, 2),
            "education_score": round(s_edu, 2),
            "education_classification": edu_class,
            "skill_details": skill_details,
            "missing_skills": missing_skills,
            "project_evidence": project_evidence,
        }

    # ---------------------------------------------------------------------- #
    # Helpers                                                                  #
    # ---------------------------------------------------------------------- #

    @staticmethod
    def _get_projects(profile: CandidateProfile) -> list[dict]:
        """Return project dicts extracted from the stored resume text."""
        try:
            from backend.app.models import Resume
            from backend.app.services.profile_extractor import ProfileExtractor

            resume = db.session.get(Resume, profile.resume_id)
            if resume and resume.raw_text:
                extracted = ProfileExtractor.extract(resume.raw_text)
                projects = extracted.get("projects") or []
                return [p for p in projects if isinstance(p, dict)]
        except Exception:
            pass
        return []

    @staticmethod
    def _project_text_from(projects: list[dict]) -> str:
        """Return concatenated project title + description text."""
        parts: list[str] = []
        for proj in projects:
            parts.append((proj.get("title") or "").lower())
            parts.append((proj.get("description") or "").lower())
        return " ".join(parts)

    @staticmethod
    def _match_project_evidence(
        required_role_skills: list[RoleSkill], projects: list[dict]
    ) -> list[dict]:
        """Return required skills that appear in a project title or description."""
        evidence: list[dict] = []
        for rs in required_role_skills:
            if rs.skill is None:
                continue
            skill_name = rs.skill.skill_name
            skill_tokens = set(re.split(r"[\s,\.;:/()\[\]]+", skill_name.lower())) - {""}
            for proj in projects:
                title = proj.get("title") or ""
                description = proj.get("description") or ""
                blob = f"{title} {description}".lower()
                blob_tokens = set(re.split(r"[\s,\.;:/()\[\]]+", blob)) - {""}
                if skill_tokens & blob_tokens:
                    excerpt = (description or title).strip()
                    evidence.append({
                        "skill_name": skill_name,
                        "project_title": title.strip() or "Untitled project",
                        "excerpt": excerpt[:240],
                    })
                    break
        return evidence

    @staticmethod
    def _compute_project_score(
        required_role_skills: list[RoleSkill], project_text: str
    ) -> float:
        """
        Return the fraction (×100) of required skills mentioned in project text.
        Returns 0.0 if there are no required skills or no project text.
        """
        if not required_role_skills or not project_text:
            return 0.0

        project_tokens = set(re.split(r"[\s,\.;:/()\[\]]+", project_text)) - {""}

        covered = 0
        for rs in required_role_skills:
            skill_lower = rs.skill.skill_name.lower()
            skill_tokens = set(re.split(r"[\s,\.;:/()\[\]]+", skill_lower)) - {""}
            if skill_tokens & project_tokens:
                covered += 1

        return (covered / len(required_role_skills)) * 100

    @staticmethod
    def _classify_education(
        profile: CandidateProfile, role: CareerRole
    ) -> tuple[str, float]:
        """
        Return (classification_string, score_value).
        classification: "Meets" | "Partially Meets" | "Does Not Meet"
        score_value:    100   |   50               |   0
        """
        # Determine candidate's highest degree rank
        highest_qual: Qualification | None = next(
            (q for q in profile.qualifications if q.is_highest), None
        )
        if highest_qual is None and profile.qualifications:
            highest_qual = profile.qualifications[0]

        candidate_rank: int = 0  # default "No Degree"
        if highest_qual and highest_qual.degree:
            # Try exact match first, then case-insensitive prefix match
            degree = highest_qual.degree.strip()
            if degree in DEGREE_RANK:
                candidate_rank = DEGREE_RANK[degree]
            else:
                # Try partial / case-insensitive match
                degree_lower = degree.lower()
                for key, rank in DEGREE_RANK.items():
                    if key.lower() in degree_lower or degree_lower in key.lower():
                        candidate_rank = max(candidate_rank, rank)

        # Determine required degree rank from role's min_qual_level field
        required_rank: int = MatchEngine._parse_min_qual_level(role.min_qual_level)

        diff = required_rank - candidate_rank
        if diff <= 0:
            return "Meets", 100.0
        elif diff == 1:
            return "Partially Meets", 50.0
        else:
            return "Does Not Meet", 0.0

    @staticmethod
    def _parse_min_qual_level(min_qual_level: str | None) -> int:
        """
        Parse the role's min_qual_level string and return the minimum DEGREE_RANK value.

        The field contains strings like:
          "B.Tech/B.E./BCA or equivalent"
          "B.Sc/B.Tech/BCA or equivalent"
          "M.Tech or equivalent"
        """
        if not min_qual_level:
            return 0

        # Try to find any DEGREE_RANK key inside the string (longest keys first to avoid
        # matching "B.Sc" inside "M.Sc")
        sorted_keys = sorted(DEGREE_RANK.keys(), key=len, reverse=True)
        found_ranks: list[int] = []
        for key in sorted_keys:
            if re.search(r"\b" + re.escape(key) + r"\b", min_qual_level, re.IGNORECASE):
                found_ranks.append(DEGREE_RANK[key])

        # The minimum required rank is the highest among mentioned degrees
        # (the role lists alternatives; the highest rank among them is the target)
        # Actually we want the MINIMUM rank — any of these qualifies.
        # To "meet" the requirement you need AT LEAST the MINIMUM rank listed.
        return min(found_ranks) if found_ranks else 0

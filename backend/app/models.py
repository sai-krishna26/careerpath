"""
SQLAlchemy ORM models for CareerPath.

Mirrors the 19-table MySQL schema from the design document.
"""
from datetime import datetime

from backend.app import db


# ------------------------------------------------------------------ #
# Core identity                                                        #
# ------------------------------------------------------------------ #

class Resume(db.Model):
    __tablename__ = "resumes"

    resume_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    original_name = db.Column(db.String(255), nullable=False)
    stored_path = db.Column(db.String(512), nullable=False)
    mime_type = db.Column(db.String(100), nullable=False)
    file_size_bytes = db.Column(db.Integer, nullable=False)
    raw_text = db.Column(db.Text)
    uploaded_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    deleted_at = db.Column(db.DateTime)

    profile = db.relationship("CandidateProfile", back_populates="resume", uselist=False)


class CandidateProfile(db.Model):
    __tablename__ = "candidate_profiles"

    profile_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.resume_id"), nullable=False)
    full_name = db.Column(db.String(200))
    email = db.Column(db.String(254))
    phone = db.Column(db.String(20))
    location = db.Column(db.String(200))
    experience_level = db.Column(
        db.Enum("Fresher", "Limited Experience", "Experienced"), nullable=False
    )
    total_exp_months = db.Column(db.SmallInteger, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    resume = db.relationship("Resume", back_populates="profile")
    qualifications = db.relationship("Qualification", back_populates="profile", cascade="all, delete-orphan")
    candidate_skills = db.relationship("CandidateSkill", back_populates="profile", cascade="all, delete-orphan")
    career_recommendations = db.relationship("CareerRecommendation", back_populates="profile", cascade="all, delete-orphan")
    match_results = db.relationship("ResumeMatchResult", back_populates="profile", cascade="all, delete-orphan")
    roadmaps = db.relationship("LearningRoadmap", back_populates="profile", cascade="all, delete-orphan")
    guidance = db.relationship("ApplicationGuidance", back_populates="profile", cascade="all, delete-orphan")
    saved_jobs = db.relationship("SavedJob", back_populates="profile", cascade="all, delete-orphan")


class Qualification(db.Model):
    __tablename__ = "qualifications"

    qual_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    profile_id = db.Column(db.Integer, db.ForeignKey("candidate_profiles.profile_id"), nullable=False)
    degree = db.Column(db.String(200))
    field_of_study = db.Column(db.String(200))
    institution = db.Column(db.String(300))
    graduation_year = db.Column(db.SmallInteger)
    is_highest = db.Column(db.Boolean, nullable=False, default=False)

    profile = db.relationship("CandidateProfile", back_populates="qualifications")


# ------------------------------------------------------------------ #
# Skills catalogue (shared)                                           #
# ------------------------------------------------------------------ #

class Skill(db.Model):
    __tablename__ = "skills"

    skill_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    skill_name = db.Column(db.String(200), nullable=False, unique=True)
    category = db.Column(db.String(100))

    candidate_skills = db.relationship("CandidateSkill", back_populates="skill")
    role_skills = db.relationship("RoleSkill", back_populates="skill")
    job_skill_requirements = db.relationship("JobSkillRequirement", back_populates="skill")
    evidence = db.relationship("JobResearchEvidence", back_populates="skill")


class CandidateSkill(db.Model):
    __tablename__ = "candidate_skills"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    profile_id = db.Column(db.Integer, db.ForeignKey("candidate_profiles.profile_id"), nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.skill_id"), nullable=False)
    source = db.Column(db.Enum("extracted", "manual"), nullable=False, default="extracted")

    profile = db.relationship("CandidateProfile", back_populates="candidate_skills")
    skill = db.relationship("Skill", back_populates="candidate_skills")


# ------------------------------------------------------------------ #
# Career roles and recommendations                                     #
# ------------------------------------------------------------------ #

class CareerRole(db.Model):
    __tablename__ = "career_roles"

    role_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    role_name = db.Column(db.String(200), nullable=False, unique=True)
    description = db.Column(db.Text)
    min_qual_level = db.Column(db.String(100))

    role_skills = db.relationship("RoleSkill", back_populates="role", cascade="all, delete-orphan")
    recommendations = db.relationship("CareerRecommendation", back_populates="role")
    match_results = db.relationship("ResumeMatchResult", back_populates="role")
    job_listings = db.relationship("JobListing", back_populates="role")
    pulse_updates = db.relationship("MarketPulseUpdate", back_populates="role")
    roadmaps = db.relationship("LearningRoadmap", back_populates="role")


class RoleSkill(db.Model):
    __tablename__ = "role_skills"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    role_id = db.Column(db.Integer, db.ForeignKey("career_roles.role_id"), nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.skill_id"), nullable=False)
    importance = db.Column(db.Enum("required", "preferred"), nullable=False)

    role = db.relationship("CareerRole", back_populates="role_skills")
    skill = db.relationship("Skill", back_populates="role_skills")


class CareerRecommendation(db.Model):
    __tablename__ = "career_recommendations"

    rec_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    profile_id = db.Column(db.Integer, db.ForeignKey("candidate_profiles.profile_id"), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey("career_roles.role_id"), nullable=False)
    rank_order = db.Column(db.SmallInteger, nullable=False)
    alignment_pct = db.Column(db.Numeric(5, 2), nullable=False)
    reason_text = db.Column(db.Text)
    selected_at = db.Column(db.DateTime)

    profile = db.relationship("CandidateProfile", back_populates="career_recommendations")
    role = db.relationship("CareerRole", back_populates="recommendations")


# ------------------------------------------------------------------ #
# Match analysis                                                       #
# ------------------------------------------------------------------ #

class ResumeMatchResult(db.Model):
    __tablename__ = "resume_match_results"

    match_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    profile_id = db.Column(db.Integer, db.ForeignKey("candidate_profiles.profile_id"), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey("career_roles.role_id"), nullable=False)
    overall_score = db.Column(db.Numeric(5, 2), nullable=False)
    req_skills_score = db.Column(db.Numeric(5, 2))
    pref_skills_score = db.Column(db.Numeric(5, 2))
    project_score = db.Column(db.Numeric(5, 2))
    education_score = db.Column(db.Numeric(5, 2))
    computed_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    profile = db.relationship("CandidateProfile", back_populates="match_results")
    role = db.relationship("CareerRole", back_populates="match_results")
    skill_match_details = db.relationship("SkillMatchDetail", back_populates="match_result", cascade="all, delete-orphan")


class SkillMatchDetail(db.Model):
    __tablename__ = "skill_match_details"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    match_id = db.Column(db.Integer, db.ForeignKey("resume_match_results.match_id"), nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.skill_id"), nullable=False)
    match_type = db.Column(db.Enum("Exact Match", "Related Match", "Missing"), nullable=False)
    importance = db.Column(db.Enum("required", "preferred"), nullable=False)

    match_result = db.relationship("ResumeMatchResult", back_populates="skill_match_details")
    skill = db.relationship("Skill")


# ------------------------------------------------------------------ #
# Job market                                                           #
# ------------------------------------------------------------------ #

class JobSource(db.Model):
    __tablename__ = "job_sources"

    source_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    source_name = db.Column(db.String(100), nullable=False)
    base_url = db.Column(db.String(512), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    job_listings = db.relationship("JobListing", back_populates="source")


class JobListing(db.Model):
    __tablename__ = "job_listings"

    job_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    source_id = db.Column(db.Integer, db.ForeignKey("job_sources.source_id"), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey("career_roles.role_id"))
    external_id = db.Column(db.String(300))
    job_title = db.Column(db.String(300), nullable=False)
    company_name = db.Column(db.String(300), nullable=False)
    city = db.Column(db.String(100))
    work_mode = db.Column(db.Enum("On-site", "Hybrid", "Remote"), nullable=False)
    exp_required_min = db.Column(db.SmallInteger)
    exp_required_max = db.Column(db.SmallInteger)
    qual_requirement = db.Column(db.String(200))
    source_url = db.Column(db.String(1024))
    verification_label = db.Column(
        db.Enum("Verified", "Unverified", "Stale"), nullable=False, default="Unverified"
    )
    retrieved_at = db.Column(db.DateTime)

    source = db.relationship("JobSource", back_populates="job_listings")
    role = db.relationship("CareerRole", back_populates="job_listings")
    skill_requirements = db.relationship("JobSkillRequirement", back_populates="job", cascade="all, delete-orphan")
    evidence = db.relationship("JobResearchEvidence", back_populates="job")
    saved_by = db.relationship("SavedJob", back_populates="job", cascade="all, delete-orphan")


class JobSkillRequirement(db.Model):
    __tablename__ = "job_skill_requirements"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    job_id = db.Column(db.Integer, db.ForeignKey("job_listings.job_id"), nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.skill_id"), nullable=False)
    importance = db.Column(db.Enum("required", "preferred"), nullable=False)

    job = db.relationship("JobListing", back_populates="skill_requirements")
    skill = db.relationship("Skill", back_populates="job_skill_requirements")


class JobResearchEvidence(db.Model):
    __tablename__ = "job_research_evidence"

    evidence_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.skill_id"), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey("job_listings.job_id"))
    company_name = db.Column(db.String(300))
    job_title = db.Column(db.String(300))
    city = db.Column(db.String(100))
    exp_requirement = db.Column(db.String(100))
    exact_skill_text = db.Column(db.Text)
    importance = db.Column(db.Enum("required", "preferred"))
    source_url = db.Column(db.String(1024))
    collected_at = db.Column(db.Date)

    skill = db.relationship("Skill", back_populates="evidence")
    job = db.relationship("JobListing", back_populates="evidence")


# ------------------------------------------------------------------ #
# Market pulse                                                         #
# ------------------------------------------------------------------ #

class MarketPulseUpdate(db.Model):
    __tablename__ = "market_pulse_updates"

    pulse_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    role_id = db.Column(db.Integer, db.ForeignKey("career_roles.role_id"), nullable=False)
    new_postings_24h = db.Column(db.Integer, nullable=False, default=0)
    active_openings = db.Column(db.Integer, nullable=False, default=0)
    recorded_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    role = db.relationship("CareerRole", back_populates="pulse_updates")


class LayoffAnnouncement(db.Model):
    __tablename__ = "layoff_announcements"

    layoff_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    company_name = db.Column(db.String(300), nullable=False)
    announced_date = db.Column(db.Date, nullable=False)
    roles_affected = db.Column(db.Integer)
    scope_desc = db.Column(db.Text)
    source_url = db.Column(db.String(1024))
    confidence = db.Column(db.Enum("High", "Medium", "Low"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)


# ------------------------------------------------------------------ #
# Roadmap                                                              #
# ------------------------------------------------------------------ #

class LearningRoadmap(db.Model):
    __tablename__ = "learning_roadmaps"

    roadmap_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    profile_id = db.Column(db.Integer, db.ForeignKey("candidate_profiles.profile_id"), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey("career_roles.role_id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    profile = db.relationship("CandidateProfile", back_populates="roadmaps")
    role = db.relationship("CareerRole", back_populates="roadmaps")
    tasks = db.relationship("RoadmapTask", back_populates="roadmap", cascade="all, delete-orphan")


class RoadmapTask(db.Model):
    __tablename__ = "roadmap_tasks"

    task_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    roadmap_id = db.Column(db.Integer, db.ForeignKey("learning_roadmaps.roadmap_id"), nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.skill_id"))
    week_number = db.Column(db.SmallInteger, nullable=False)
    task_description = db.Column(db.Text, nullable=False)
    resource_title = db.Column(db.String(300))
    resource_url = db.Column(db.String(1024))
    resource_is_free = db.Column(db.Boolean, nullable=False, default=True)
    is_completed = db.Column(db.Boolean, nullable=False, default=False)
    completed_at = db.Column(db.DateTime)

    roadmap = db.relationship("LearningRoadmap", back_populates="tasks")
    skill = db.relationship("Skill")


# ------------------------------------------------------------------ #
# Guidance                                                             #
# ------------------------------------------------------------------ #

class ApplicationGuidance(db.Model):
    __tablename__ = "application_guidance"

    guidance_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    profile_id = db.Column(db.Integer, db.ForeignKey("candidate_profiles.profile_id"), nullable=False)
    template_type = db.Column(
        db.Enum("linkedin_referral", "recruiter_cold", "job_application", "follow_up"),
        nullable=False,
    )
    template_text = db.Column(db.Text, nullable=False)
    last_edited_at = db.Column(db.DateTime)

    profile = db.relationship("CandidateProfile", back_populates="guidance")


# ------------------------------------------------------------------ #
# Saved jobs                                                           #
# ------------------------------------------------------------------ #

class SavedJob(db.Model):
    __tablename__ = "saved_jobs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    profile_id = db.Column(db.Integer, db.ForeignKey("candidate_profiles.profile_id"), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey("job_listings.job_id"), nullable=False)
    saved_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint("profile_id", "job_id", name="uq_saved"),)

    profile = db.relationship("CandidateProfile", back_populates="saved_jobs")
    job = db.relationship("JobListing", back_populates="saved_by")

-- CareerPath MySQL 8.x schema
-- Run this once to create all tables in an empty `careerpath` database.

CREATE DATABASE IF NOT EXISTS careerpath
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE careerpath;

-- ------------------------------------------------------------------ --
-- Core identity                                                        --
-- ------------------------------------------------------------------ --

CREATE TABLE IF NOT EXISTS resumes (
    resume_id       INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    original_name   VARCHAR(255)       NOT NULL,
    stored_path     VARCHAR(512)       NOT NULL,
    mime_type       VARCHAR(100)       NOT NULL,
    file_size_bytes INT UNSIGNED       NOT NULL,
    raw_text        LONGTEXT,
    uploaded_at     DATETIME           NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at      DATETIME
);

CREATE TABLE IF NOT EXISTS candidate_profiles (
    profile_id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    resume_id           INT UNSIGNED NOT NULL,
    full_name           VARCHAR(200),
    email               VARCHAR(254),
    phone               VARCHAR(20),
    location            VARCHAR(200),
    experience_level    ENUM('Fresher','Limited Experience','Experienced') NOT NULL,
    total_exp_months    SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    created_at          DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (resume_id) REFERENCES resumes(resume_id)
);

CREATE TABLE IF NOT EXISTS qualifications (
    qual_id         INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profile_id      INT UNSIGNED NOT NULL,
    degree          VARCHAR(200),
    field_of_study  VARCHAR(200),
    institution     VARCHAR(300),
    graduation_year SMALLINT UNSIGNED,
    is_highest      TINYINT(1) NOT NULL DEFAULT 0,
    FOREIGN KEY (profile_id) REFERENCES candidate_profiles(profile_id)
);

-- ------------------------------------------------------------------ --
-- Skills catalogue (shared)                                           --
-- ------------------------------------------------------------------ --

CREATE TABLE IF NOT EXISTS skills (
    skill_id    INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    skill_name  VARCHAR(200) NOT NULL,
    category    VARCHAR(100),
    UNIQUE KEY uq_skill_name (skill_name)
);

CREATE TABLE IF NOT EXISTS candidate_skills (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profile_id  INT UNSIGNED NOT NULL,
    skill_id    INT UNSIGNED NOT NULL,
    source      ENUM('extracted','manual') NOT NULL DEFAULT 'extracted',
    FOREIGN KEY (profile_id) REFERENCES candidate_profiles(profile_id),
    FOREIGN KEY (skill_id)   REFERENCES skills(skill_id)
);

-- ------------------------------------------------------------------ --
-- Career roles and recommendations                                    --
-- ------------------------------------------------------------------ --

CREATE TABLE IF NOT EXISTS career_roles (
    role_id             INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    role_name           VARCHAR(200) NOT NULL,
    description         TEXT,
    min_qual_level      VARCHAR(100),
    UNIQUE KEY uq_role_name (role_name)
);

CREATE TABLE IF NOT EXISTS role_skills (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    role_id     INT UNSIGNED NOT NULL,
    skill_id    INT UNSIGNED NOT NULL,
    importance  ENUM('required','preferred') NOT NULL,
    FOREIGN KEY (role_id)  REFERENCES career_roles(role_id),
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id)
);

CREATE TABLE IF NOT EXISTS career_recommendations (
    rec_id              INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profile_id          INT UNSIGNED NOT NULL,
    role_id             INT UNSIGNED NOT NULL,
    rank_order          TINYINT UNSIGNED NOT NULL,
    alignment_pct       DECIMAL(5,2)  NOT NULL,
    reason_text         TEXT,
    selected_at         DATETIME,
    FOREIGN KEY (profile_id) REFERENCES candidate_profiles(profile_id),
    FOREIGN KEY (role_id)    REFERENCES career_roles(role_id)
);

-- ------------------------------------------------------------------ --
-- Match analysis                                                      --
-- ------------------------------------------------------------------ --

CREATE TABLE IF NOT EXISTS resume_match_results (
    match_id            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profile_id          INT UNSIGNED NOT NULL,
    role_id             INT UNSIGNED NOT NULL,
    overall_score       DECIMAL(5,2)  NOT NULL,
    req_skills_score    DECIMAL(5,2),
    pref_skills_score   DECIMAL(5,2),
    project_score       DECIMAL(5,2),
    education_score     DECIMAL(5,2),
    computed_at         DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (profile_id) REFERENCES candidate_profiles(profile_id),
    FOREIGN KEY (role_id)    REFERENCES career_roles(role_id)
);

CREATE TABLE IF NOT EXISTS skill_match_details (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    match_id    INT UNSIGNED NOT NULL,
    skill_id    INT UNSIGNED NOT NULL,
    match_type  ENUM('Exact Match','Related Match','Missing') NOT NULL,
    importance  ENUM('required','preferred') NOT NULL,
    FOREIGN KEY (match_id) REFERENCES resume_match_results(match_id),
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id)
);

-- ------------------------------------------------------------------ --
-- Job market                                                          --
-- ------------------------------------------------------------------ --

CREATE TABLE IF NOT EXISTS job_sources (
    source_id   INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    source_name VARCHAR(100) NOT NULL,
    base_url    VARCHAR(512) NOT NULL,
    is_active   TINYINT(1)   NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS job_listings (
    job_id              INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    source_id           INT UNSIGNED NOT NULL,
    role_id             INT UNSIGNED,
    external_id         VARCHAR(300),
    job_title           VARCHAR(300) NOT NULL,
    company_name        VARCHAR(300) NOT NULL,
    city                VARCHAR(100),
    work_mode           ENUM('On-site','Hybrid','Remote') NOT NULL,
    exp_required_min    TINYINT UNSIGNED,
    exp_required_max    TINYINT UNSIGNED,
    qual_requirement    VARCHAR(200),
    source_url          VARCHAR(1024),
    verification_label  ENUM('Verified','Unverified','Stale') NOT NULL DEFAULT 'Unverified',
    retrieved_at        DATETIME,
    FOREIGN KEY (source_id) REFERENCES job_sources(source_id),
    FOREIGN KEY (role_id)   REFERENCES career_roles(role_id)
);

CREATE TABLE IF NOT EXISTS job_skill_requirements (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    job_id      INT UNSIGNED NOT NULL,
    skill_id    INT UNSIGNED NOT NULL,
    importance  ENUM('required','preferred') NOT NULL,
    FOREIGN KEY (job_id)   REFERENCES job_listings(job_id),
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id)
);

CREATE TABLE IF NOT EXISTS job_research_evidence (
    evidence_id     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    skill_id        INT UNSIGNED NOT NULL,
    job_id          INT UNSIGNED,
    company_name    VARCHAR(300),
    job_title       VARCHAR(300),
    city            VARCHAR(100),
    exp_requirement VARCHAR(100),
    exact_skill_text TEXT,
    importance      ENUM('required','preferred'),
    source_url      VARCHAR(1024),
    collected_at    DATE,
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id),
    FOREIGN KEY (job_id)   REFERENCES job_listings(job_id)
);

-- ------------------------------------------------------------------ --
-- Market pulse                                                        --
-- ------------------------------------------------------------------ --

CREATE TABLE IF NOT EXISTS market_pulse_updates (
    pulse_id            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    role_id             INT UNSIGNED NOT NULL,
    new_postings_24h    INT UNSIGNED NOT NULL DEFAULT 0,
    active_openings     INT UNSIGNED NOT NULL DEFAULT 0,
    recorded_at         DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (role_id) REFERENCES career_roles(role_id)
);

CREATE TABLE IF NOT EXISTS layoff_announcements (
    layoff_id       INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    company_name    VARCHAR(300) NOT NULL,
    announced_date  DATE         NOT NULL,
    roles_affected  INT UNSIGNED,
    scope_desc      TEXT,
    source_url      VARCHAR(1024),
    confidence      ENUM('High','Medium','Low') NOT NULL,
    created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------------ --
-- Roadmap                                                             --
-- ------------------------------------------------------------------ --

CREATE TABLE IF NOT EXISTS learning_roadmaps (
    roadmap_id  INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profile_id  INT UNSIGNED NOT NULL,
    role_id     INT UNSIGNED NOT NULL,
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (profile_id) REFERENCES candidate_profiles(profile_id),
    FOREIGN KEY (role_id)    REFERENCES career_roles(role_id)
);

CREATE TABLE IF NOT EXISTS roadmap_tasks (
    task_id             INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    roadmap_id          INT UNSIGNED NOT NULL,
    skill_id            INT UNSIGNED,
    week_number         TINYINT UNSIGNED NOT NULL,
    task_description    TEXT NOT NULL,
    resource_title      VARCHAR(300),
    resource_url        VARCHAR(1024),
    resource_is_free    TINYINT(1) NOT NULL DEFAULT 1,
    is_completed        TINYINT(1) NOT NULL DEFAULT 0,
    completed_at        DATETIME,
    FOREIGN KEY (roadmap_id) REFERENCES learning_roadmaps(roadmap_id),
    FOREIGN KEY (skill_id)   REFERENCES skills(skill_id)
);

-- ------------------------------------------------------------------ --
-- Guidance                                                            --
-- ------------------------------------------------------------------ --

CREATE TABLE IF NOT EXISTS application_guidance (
    guidance_id     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profile_id      INT UNSIGNED NOT NULL,
    template_type   ENUM('linkedin_referral','recruiter_cold','job_application','follow_up') NOT NULL,
    template_text   TEXT NOT NULL,
    last_edited_at  DATETIME,
    FOREIGN KEY (profile_id) REFERENCES candidate_profiles(profile_id)
);

-- ------------------------------------------------------------------ --
-- Saved jobs                                                          --
-- ------------------------------------------------------------------ --

CREATE TABLE IF NOT EXISTS saved_jobs (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profile_id  INT UNSIGNED NOT NULL,
    job_id      INT UNSIGNED NOT NULL,
    saved_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (profile_id) REFERENCES candidate_profiles(profile_id),
    FOREIGN KEY (job_id)     REFERENCES job_listings(job_id),
    UNIQUE KEY uq_saved (profile_id, job_id)
);

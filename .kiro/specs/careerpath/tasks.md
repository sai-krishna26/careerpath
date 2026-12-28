# Implementation Plan: CareerPath

## Overview

CareerPath is a locally-hosted career intelligence tool built with React.js (frontend), Python Flask (backend), and MySQL 8.x (database). The implementation follows the linear user journey: resume upload → profile extraction → career recommendations → match analysis → job discovery → evidence review → market pulse → learning roadmap → application guidance. Each phase builds directly on the previous, so the phases must be implemented in order.

The backend is organized as Flask blueprints under `backend/app/blueprints/`. All property-based tests use Hypothesis (Python) and are tagged with the property they validate. Frontend component tests use React Testing Library.

---

## Tasks

- [x] 1. Phase 1 - Project Setup
  - Initialize the Flask app using the application factory pattern (`create_app()`)
  - Configure SQLAlchemy with MySQL 8.x connection string read from `.env` via `python-dotenv`
  - Set `MAX_CONTENT_LENGTH = 5 * 1024 * 1024` and `UPLOAD_DIR` in Flask config
  - Scaffold the React frontend using Vite (or CRA) targeting port 3000
  - Configure `flask-cors` to allow requests from `http://localhost:3000` only
  - Create `.env.example` with placeholder keys for `DATABASE_URL`, `SECRET_KEY`, and `UPLOAD_DIR`; add `.env` to `.gitignore`
  - Create `CandidateContext.jsx` with `profile_id`, `role_id`, and `resume_id` global state
  - Create `api.js` Axios instance with base URL `http://localhost:5000` and request/response interceptors
  - Add top-level navigation component linking all eight page routes
  - Create the global Flask error handler returning `{"error": "An unexpected error occurred"}` for 500-level errors; configure rotating file log for full tracebacks
  - _Requirements: 12.1, 12.5_

- [x] 2. Phase 2 - Resume Processing
  - [x] 2.1 Implement the `/api/resume/upload` endpoint (POST) in the `resume` blueprint
    - Validate file extension (`.pdf` or `.docx`), file size (≤ 5 MB), and MIME type via `python-magic` independently of the filename
    - Sanitize filename with `werkzeug.utils.secure_filename` and verify resolved path falls within `UPLOAD_DIR` before writing
    - Store a row in `resumes` with `original_name`, `stored_path`, `mime_type`, `file_size_bytes`
    - Return `{"resume_id": ..., "session_token": ...}` on success; return descriptive 400/413 errors on failure
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 12.2, 12.4_

  - [ ]* 2.2 Write property tests for file validation (Properties 1–3, 30)
    - **Property 1: File format and extension gate** - generate random extensions; assert only `.pdf` and `.docx` are accepted
    - **Property 2: File size boundary enforcement** - generate file sizes around the 5 MB boundary; assert ≤ 5 MB accepted, > 5 MB rejected
    - **Property 3: Path traversal rejection** - generate filenames with `../`, `..\\`, absolute prefixes, encoded variants; assert all rejected
    - **Property 30: MIME type mismatch rejection** - generate mismatched content/extension pairs; assert all rejected
    - **Validates: Requirements 1.1, 1.2, 1.3, 1.4, 1.5, 12.4**

  - [x] 2.3 Implement PDF and DOCX text extraction in `Resume_Processor`
    - Extract raw text from PDF files using PyMuPDF (`fitz`) with a fallback to `pdfplumber`
    - Extract raw text from DOCX files using `python-docx`
    - Store extracted `raw_text` in the `resumes` table row
    - _Requirements: 1.6, 1.7_

  - [ ]* 2.4 Write property test for resume round-trip storage (Property 4)
    - **Property 4: Resume round-trip storage** - upload a synthetic file with known text; retrieve the stored record; assert `raw_text` contains the known text
    - **Validates: Requirements 1.6**

  - [x] 2.5 Implement `Profile_Extractor` rule-based extraction (`/api/profile/extract` POST)
    - Use regex and heuristics to extract: full name, email, phone, location, highest qualification, field of study, graduation year, skills, project titles/descriptions, certifications, work experience entries
    - Store results across `candidate_profiles`, `qualifications`, `candidate_skills`, and `skills` tables using parameterized queries
    - Classify experience level: 0–12 months → "Fresher", 13–36 months → "Limited Experience", > 36 months → "Experienced"
    - Return full structured profile; return `null` for any field that cannot be extracted (do not guess)
    - _Requirements: 2.1, 2.2, 2.6, 12.3_

  - [ ]* 2.6 Write property tests for profile extraction (Properties 5, 6)
    - **Property 5: Experience level classification** - generate integers from 0 to 600 months; assert exact boundary classification at 0, 12, 13, 36, 37
    - **Property 6: Profile field extraction completeness** - generate synthetic resume text with known field values; assert each known value appears in the corresponding extracted field
    - **Validates: Requirements 2.2, 2.1**

  - [x] 2.7 Implement profile GET and PUT endpoints
    - `GET /api/profile/{profile_id}` - return all extracted fields
    - `PUT /api/profile/{profile_id}` - accept corrected field values; persist to database; return updated profile
    - _Requirements: 2.3, 2.4, 2.5_

  - [ ]* 2.8 Write property test for profile correction round-trip (Property 7)
    - **Property 7: Profile correction round-trip** - submit a PUT with an arbitrary corrected field value; GET the same profile; assert the corrected field equals the submitted value and no other fields changed
    - **Validates: Requirements 2.4**

  - [x] 2.9 Build the `UploadPage.jsx` with `FileUploader.jsx`
    - Drag-and-drop zone and file picker; display toast errors for format, size, and MIME rejection messages returned by the API
    - On success, store `resume_id` in `CandidateContext` and navigate to `ProfileReviewPage`
    - _Requirements: 1.1, 1.3, 1.4_

  - [x] 2.10 Build `ProfileReviewPage.jsx` with inline edit
    - Render all extracted fields; show blank fields with an "Add manually" prompt
    - On field edit, call `PUT /api/profile/{profile_id}` and show the updated value
    - _Requirements: 2.3, 2.4, 2.5_

  - [x] 2.11 Checkpoint - Ensure all Phase 2 tests pass
    - Ensure all tests pass, ask the user if questions arise.

- [x] 3. Phase 3 - Career Recommendations
  - [x] 3.1 Seed `career_roles` and `role_skills` tables
    - Write a seed script populating representative roles (e.g., Software Engineer, Data Analyst, Frontend Developer, QA Engineer, DevOps Engineer) with required and preferred skills
    - _Requirements: 3.1, 3.2_

  - [x] 3.2 Implement `Career_Recommender` logic and `/api/career/recommendations/{profile_id}` endpoint
    - Rank roles by weighted skill overlap between candidate skills/qualifications/projects and role skill requirements
    - Return 3–5 recommendations with `rank_order`, `alignment_pct`, and `reason_text`; sort descending by `alignment_pct`
    - Store recommendations in `career_recommendations`; set `selected_at` on role selection
    - Ensure scoring uses only skills, qualifications, and projects - no personal attributes
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.7, 11.1_

  - [ ]* 3.3 Write property tests for recommendations (Properties 8, 9, 10)
    - **Property 8: Recommendation count invariant** - generate varied complete profiles; assert each produces 3–5 recommendations
    - **Property 9: Recommendation completeness and sort order** - assert every recommendation has non-empty `reason_text`, `alignment_pct` ∈ [0.00, 100.00], and the list is sorted descending
    - **Property 10: Bias-free scoring invariant** - generate profile pairs identical in skills/quals/projects but differing in name, implied gender, implied age; assert identical scores for the same role
    - **Validates: Requirements 3.1, 3.3, 3.4, 3.7, 11.1**

  - [x] 3.4 Implement `POST /api/career/select` endpoint
    - Validate `profile_id` and `role_id`; set `selected_at` on the matching recommendation row; store `role_id` in session
    - _Requirements: 3.6_

  - [x] 3.5 Build `RecommendationsPage.jsx` with career path cards
    - Display each recommendation as a card with role name, alignment percentage, reason, and a "Select this path" button
    - Render `DisclaimerBanner.jsx` stating scores represent skill alignment only, not hiring predictions
    - On selection, store `role_id` in `CandidateContext` and navigate to `MatchAnalysisPage`
    - _Requirements: 3.3, 3.4, 3.5, 3.6, 11.2_

- [x] 4. Phase 4 - Resume Match Engine
  - [x] 4.1 Implement `Match_Engine` scoring logic and `/api/match/{profile_id}/{role_id}` endpoint
    - Compute `overall_score = 0.60 * s_req + 0.20 * s_pref + 0.15 * s_proj + 0.05 * s_edu`, rounded to two decimal places
    - Classify each role skill as "Exact Match", "Related Match", or "Missing" - the three sets must be pairwise disjoint and their union must equal all role skills
    - Classify education as "Meets", "Partially Meets", or "Does Not Meet"
    - Store results in `resume_match_results` and `skill_match_details` using parameterized queries
    - Scoring must use only extracted skills, project descriptions, qualifications, certifications, and years of experience
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.6, 4.7, 11.1, 12.3_

  - [ ]* 4.2 Write property tests for match engine (Properties 10, 11, 12, 13)
    - **Property 11: Weighted alignment score formula** - generate 4 floats in [0, 100]; assert computed score equals `0.60*s_req + 0.20*s_pref + 0.15*s_proj + 0.05*s_edu` rounded to 2 dp
    - **Property 12: Skill classification partition** - for any (profile, role) pair, assert three sets are pairwise disjoint, their union equals all role skills, and every "Missing" skill has a roadmap link
    - **Property 13: Qualification classification** - for any (candidate qual, role requirement) pair, assert exactly one of "Meets", "Partially Meets", "Does Not Meet" - never null
    - **Property 10: Bias-free scoring (match)** - same as 3.3 property 10 but applied to match scores
    - **Validates: Requirements 4.2, 4.3, 4.4, 4.7, 11.1**

  - [x] 4.3 Build `MatchAnalysisPage.jsx`
    - Display `AlignmentGauge.jsx` (Recharts radial gauge) with the overall score
    - Display scoring weights (60/20/15/5) alongside the score
    - Render `SkillTag.jsx` badges in three separate lists: exact match, related match, missing
    - Show education classification and project evidence matches
    - Include a link to the roadmap for missing skills
    - Render `DisclaimerBanner.jsx`
    - _Requirements: 4.1, 4.4, 4.5, 4.6, 4.7, 4.8, 11.2_

  - [x] 4.4 Checkpoint - Ensure all Phase 4 tests pass
    - Ensure all tests pass, ask the user if questions arise.

- [ ] 5. Phase 5 - Job Market Integration
  - [x] 5.1 Seed `job_sources` table
    - Insert rows for all Approved_Sources: Naukri, LinkedIn Jobs, Indeed India, Foundit, Internshala, Wellfound, NCS
    - _Requirements: 5.6_

  - [ ] 5.2 Implement `Job_Aggregator` with ToS-compliant data retrieval
    - Retrieve listings for all 10 target locations: Bengaluru, Hyderabad, Chennai, Mysuru, Mangaluru, Kochi, Coimbatore, Mumbai, Pune, Remote/WFH
    - Store listings in `job_listings` and `job_skill_requirements` using parameterized queries
    - Assign `verification_label`: "Verified" if `retrieved_at` ≤ 48 h ago and confirmed, "Stale" if > 48 h, "Unverified" if source URL unconfirmed
    - On source unavailability, record last-refresh timestamp; do not fabricate or infer listings
    - _Requirements: 5.1, 5.2, 5.5, 5.6, 5.7_

  - [ ]* 5.3 Write property tests for job listings (Properties 14, 15, 16, 17)
    - **Property 14: Job listing city filter constraint** - assert every listing in any response has `city` ∈ the approved 10-location set
    - **Property 15: Job listing completeness** - assert every returned listing object has non-null `job_title`, `company_name`, `city`, `work_mode`, `exp_required_min`, `qual_requirement`, `source_name`, `verification_label`, `source_url`
    - **Property 16: Job listing filter correctness** - generate random filter combinations; assert every response listing satisfies all active filter predicates
    - **Property 17: Verification label age rule** - generate `retrieved_at` datetimes; assert label is "Stale" when > 48 h old, otherwise "Verified" or "Unverified"
    - **Validates: Requirements 5.2, 5.3, 5.4, 5.5, 5.8**

  - [x] 5.4 Implement `GET /api/jobs` endpoint with filter support
    - Accept query parameters: `role`, `city`, `work_mode`, `exp_level`, `qual_level`
    - Return listings with all required fields plus `source_url`; include `source_status` array noting unavailable sources and last-refresh timestamps
    - Use parameterized queries throughout
    - _Requirements: 5.3, 5.4, 5.7, 5.8, 12.3_

  - [x] 5.5 Build `JobDiscoveryPage.jsx` with `JobCard.jsx`
    - Render filter controls for role, city, work mode, experience level, qualification level
    - Display each listing as a `JobCard.jsx` tile showing all 8 required fields plus verification badge
    - Show yellow banner listing unavailable sources and last-refresh time when `source_status` indicates unavailability
    - _Requirements: 5.3, 5.4, 5.7, 5.8_

- [x] 6. Phase 6 - Job Research Evidence
  - [x] 6.1 Implement `Evidence_Engine` and `/api/evidence/skill/{skill_id}` endpoint
    - Query `job_research_evidence` for the given skill; return evidence cards with all required fields: `company_name`, `job_title`, `city`, `exp_requirement`, `exact_skill_text`, `importance`, `source_url`, `collected_at`
    - Return `analyzed_count` equal to the actual row count for that skill
    - Return empty list with a notice message when no evidence exists - never fabricate or infer evidence
    - _Requirements: 6.1, 6.2, 6.4, 6.5_

  - [ ]* 6.2 Write property tests for evidence (Properties 18, 19)
    - **Property 18: Evidence completeness and no fabrication** - for skills with evidence rows, assert at least one card returned with all 8 non-null fields; for skills with zero rows, assert empty list and notice message
    - **Property 19: Evidence count accuracy** - for any skill, assert `analyzed_count` equals the actual count of `job_research_evidence` rows for that skill in the database
    - **Validates: Requirements 6.1, 6.2, 6.4, 6.5**

  - [x] 6.3 Build `EvidencePage.jsx` with `EvidenceCard.jsx`
    - Render one `EvidenceCard.jsx` per missing skill with all required fields displayed
    - Each card has a collapsible "How do we know?" section explaining the data collection methodology
    - Show "No job description evidence currently available for this skill." when the evidence list is empty
    - _Requirements: 6.1, 6.2, 6.3, 6.4_

- [x] 7. Phase 7 - Market Pulse
  - [x] 7.1 Implement `Market_Pulse_Service` and `/api/pulse/{role_id}` endpoint
    - Compute `new_postings_24h` as the count of job listings for the role with `retrieved_at` within the past 24 hours
    - Compute `active_openings` as the total count of non-stale listings for the role
    - Return layoff announcements from `layoff_announcements` filtered to `announced_date` ≥ current date − 90 days, with all required fields
    - When no layoffs exist, return empty list; include a "no recent layoff announcements" message in the response
    - When live data is unavailable, include the last-successful-refresh timestamp - do not fabricate data
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.7_

  - [ ]* 7.2 Write property tests for market pulse (Properties 20, 21)
    - **Property 20: Market pulse count accuracy** - seed known listing records; assert `new_postings_24h` equals the count with `retrieved_at` ≤ 24 h and `active_openings` equals total non-stale count
    - **Property 21: Layoff announcement age filter** - seed announcements at various ages; assert every returned announcement has `announced_date` ≥ today − 90 days; assert all required fields are non-null
    - **Validates: Requirements 7.1, 7.2, 7.3, 7.4, 7.5**

  - [x] 7.3 Build `MarketPulsePage.jsx`
    - Display new 24-hour postings count and total active openings count
    - Render layoff announcements table with company name, date, roles affected, scope, source URL, and confidence label
    - Show "No recent layoff announcements are recorded." when the list is empty
    - Apply an age filter toggle for announcements older than 90 days
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6_

  - [x] 7.4 Checkpoint - Ensure all Phase 7 tests pass
    - Ensure all tests pass, ask the user if questions arise.

- [ ] 8. Phase 8 - Learning Roadmap
  - [ ] 8.1 Implement `Roadmap_Builder` logic and `/api/roadmap/{profile_id}/{role_id}` GET endpoint
    - Generate one roadmap entry per missing skill identified by the Match_Engine for the given profile and role
    - Each entry must include: `learning_path_description`, at least one `practical_exercise`, at least one `mini_project`, `estimated_weeks` (positive integer), and at least one learning resource with `resource_is_free = true` and a non-null `resource_url`
    - Sequence entries in topological dependency order: foundational skills before advanced skills; no skill may appear before any of its prerequisites
    - Generate a weekly action plan with 3–5 tasks per week for the full roadmap duration
    - Store roadmap in `learning_roadmaps` and `roadmap_tasks` using parameterized queries
    - Free resources must be listed before any paid resources
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.6, 12.3_

  - [ ]* 8.2 Write property tests for roadmap (Properties 22, 23, 24)
    - **Property 22: Roadmap completeness** - for any (profile, role) pair with N missing skills, assert roadmap has exactly N entries; each has non-empty description, exercise, mini-project, positive weeks, and a free resource URL
    - **Property 23: Roadmap topological order** - generate skill dependency graphs; assert the returned entry sequence is a valid topological ordering with no skill before its prerequisites
    - **Property 24: Weekly action plan task count** - for any generated roadmap, assert every distinct `week_number` has 3–5 tasks assigned
    - **Validates: Requirements 8.1, 8.2, 8.3, 8.4, 8.6**

  - [ ] 8.3 Implement `PUT /api/roadmap/task/{task_id}/complete` endpoint
    - Set `is_completed = true` and `completed_at = NOW()` for the task; persist across sessions
    - When all tasks for a given skill are complete, update the skill status to "Completed" in the profile progress view
    - _Requirements: 8.5, 8.7_

  - [ ]* 8.4 Write property test for task completion round-trip (Property 25)
    - **Property 25: Task completion round-trip** - mark any task complete via PUT; GET the roadmap; assert that task has `is_completed = true` and non-null `completed_at`; when all tasks for a skill are complete, assert skill status is "Completed"
    - **Validates: Requirements 8.5, 8.7**

  - [ ] 8.5 Build `RoadmapPage.jsx` with `RoadmapTask.jsx`
    - Display weekly plan grouped by week number with task description, resource link, and completion checkbox
    - On checkbox toggle, call `PUT /api/roadmap/task/{task_id}/complete` and reflect the updated state
    - Show overall progress (completed tasks / total tasks)
    - _Requirements: 8.2, 8.4, 8.5, 8.7_

- [ ] 9. Phase 9 - Job Application & Guidance
  - [ ] 9.1 Implement `Guidance_Module` and `/api/guidance/templates/{profile_id}` GET endpoint
    - Return exactly 4 templates covering all types: `linkedin_referral`, `recruiter_cold`, `job_application`, `follow_up`
    - Pre-populate each template's `template_text` with the candidate's name, `Target_Role` name, and at least one of their skills
    - Store templates in `application_guidance`; return the saved version on subsequent GETs
    - _Requirements: 9.1, 9.2, 9.3_

  - [ ]* 9.2 Write property tests for guidance templates (Properties 26, 27)
    - **Property 26: Template completeness and pre-population** - for any candidate profile, assert exactly 4 templates are returned covering all 4 types; each `template_text` contains the candidate's name, role name, and at least one skill
    - **Property 27: Template edit round-trip** - submit arbitrary edited text via PUT; GET templates; assert `template_text` equals the submitted text
    - **Validates: Requirements 9.1, 9.2, 9.3**

  - [ ] 9.3 Implement `PUT /api/guidance/template/{template_id}` endpoint
    - Accept updated `template_text`; persist to `application_guidance`; return the saved template
    - _Requirements: 9.3_

  - [ ] 9.4 Build `GuidancePage.jsx` with `TemplateEditor.jsx`
    - Render all 4 template types as editable text areas with a "Copy to clipboard" button per template
    - Save edits on blur or explicit save action; show the saved version on return visits
    - The copy button must write template text to clipboard only - no network request must be triggered
    - Include step-by-step written guidance section on identifying target companies, finding recruiters, requesting referrals, and following up
    - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.5_

  - [ ] 9.5 Checkpoint - Ensure all Phase 9 tests pass
    - Ensure all tests pass, ask the user if questions arise.

- [ ] 10. Phase 10 - Privacy, Security, Testing & Finalization
  - [ ] 10.1 Implement full data deletion (`DELETE /api/data/{profile_id}`)
    - Require a confirmation token to execute; display an irreversibility warning before proceeding
    - Delete uploaded resume file from the filesystem; delete all rows from `resumes`, `candidate_profiles`, `qualifications`, `candidate_skills`, `career_recommendations`, `resume_match_results`, `skill_match_details`, `learning_roadmaps`, `roadmap_tasks`, `application_guidance`, and `saved_jobs` for the profile
    - On success, return a confirmation; redirect frontend to upload screen
    - On database error, retain all data and return `{"error": "Deletion failed. Your data has been retained."}`
    - Add "Delete My Data" button to `ProfileReviewPage.jsx` with a confirmation dialog
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5_

  - [ ]* 10.2 Write property tests for data deletion (Properties 28, 29)
    - **Property 28: Full data deletion invariant** - seed a profile with rows in all 8+ associated tables; confirm deletion; query each table by `profile_id`; assert zero rows; assert resume file absent from filesystem
    - **Property 29: Deletion failure data preservation** - simulate a database error during deletion via mock; assert all data rows remain unchanged and the response contains an error message
    - **Validates: Requirements 10.2, 10.5**

  - [ ] 10.3 Add input sanitization across all endpoints
    - Validate and sanitize all query parameters, form fields, and file upload inputs before processing or storing
    - Ensure all database interactions use SQLAlchemy parameterized queries or `text()` with bound parameters - no string interpolation into SQL
    - _Requirements: 12.2, 12.3_

  - [ ]* 10.4 Write property tests for input sanitization and error handling (Properties 31, 32)
    - **Property 31: Input sanitization** - submit SQL injection patterns, XSS strings, and path traversal sequences to every API endpoint; assert stored values are sanitized and never executed as code or query logic
    - **Property 32: No stack traces in error responses** - trigger server-side errors; assert HTTP response bodies contain no Python stack trace strings, internal file paths, module names, or line numbers
    - **Validates: Requirements 12.2, 12.5**

  - [ ] 10.5 Write example-based unit tests for boundary and error cases
    - File upload: one test per error code (wrong format, oversized, MIME mismatch, path traversal)
    - Experience classification: boundary values 0, 12, 13, 36, 37 months
    - Weighted score: hand-verified input/output pairs
    - Deletion: success path and mocked DB-error failure path
    - Job listing filters: each filter type individually with a fixture dataset
    - Market pulse: empty layoffs → notice message; source unavailable → timestamp in response
    - Guidance templates: 4 templates returned with known profile data
    - _Requirements: 1.1–1.5, 2.2, 4.2, 5.4, 7.6, 9.1, 10.5_

  - [ ] 10.6 Write frontend component tests (React Testing Library)
    - `DisclaimerBanner` renders on both `MatchAnalysisPage` and `RecommendationsPage`
    - `JobCard` renders all 8 required fields for any job listing object
    - `EvidenceCard` renders the collapsible "How do we know?" section
    - `TemplateEditor` copy-to-clipboard button does not trigger any network request
    - Snapshot tests: "Delete My Data" button present on `ProfileReviewPage`; disclaimer text present on target screens
    - _Requirements: 5.3, 6.3, 9.5, 10.1, 11.2_

  - [ ] 10.7 Write integration tests
    - `Job_Aggregator` stores listings with correct `source_id` for each Approved_Source (or mocked equivalent)
    - Verification label assigned correctly when `retrieved_at` is exactly 48 hours old
    - Full deletion cascade confirmed across all associated tables via a single profile fixture
    - _Requirements: 5.5, 5.6, 10.2_

  - [ ] 10.8 Create project documentation files
    - `README.md`: project overview, local setup instructions (MySQL, Flask, React), environment variable reference, how to run dev servers and tests
    - `docs/schema.md`: annotated database schema with table descriptions and foreign key relationships derived from the 19-table MySQL DDL
    - `.env.example`: all required environment variable keys with placeholder values and inline comments
    - _Requirements: 12.1_

  - [ ] 10.9 Final checkpoint - Ensure all tests pass
    - Ensure all tests pass and all 32 correctness properties are covered. Ask the user if questions arise.

---

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster MVP, but each maps to correctness properties that verify critical invariants.
- All 32 correctness properties from the design document are covered: Properties 1–4 in Phase 2, Properties 5–7 in Phase 2, Properties 8–10 in Phase 3, Properties 10–13 in Phase 4, Properties 14–17 in Phase 5, Properties 18–19 in Phase 6, Properties 20–21 in Phase 7, Properties 22–25 in Phase 8, Properties 26–27 in Phase 9, Properties 28–32 in Phase 10.
- All property-based tests use Hypothesis (Python). Tag each test with `# Feature: careerpath, Property {N}: {short title}`.
- Frontend component tests use React Testing Library with Jest or Vitest.
- Credentials must never appear in source files - always read from `.env` via `python-dotenv`.
- The system must never act on behalf of the candidate: no outgoing emails, no job applications, clipboard copy only.

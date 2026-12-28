# Design Document — CareerPath

## Overview

CareerPath is a locally-hosted career intelligence tool for freshers and early-career candidates in India. It runs as a React.js single-page application talking to a Python Flask REST API backed by MySQL 8.x, all on a single Windows machine. There is no cloud deployment, no external AI service, and no job-posting functionality — the system reads, analyzes, and advises.

The user journey is linear and stateful: upload resume → extract profile → choose a career path → see match analysis → explore job market → review roadmap → access outreach templates. Each stage depends on data from the stage before it, so the backend is organized around that pipeline.

**Key design constraints:**
- Resume parsing uses only local libraries (PyMuPDF / pdfplumber for PDF, python-docx for DOCX) — no paid APIs
- Extraction is rule-based (regex, heuristics) — no LLM calls
- Job data comes only from Approved_Sources via ToS-compliant access
- Credentials live in `.env` files, never in source code
- The system never acts on behalf of the candidate (no outgoing emails, no job applications)

---

## Architecture

```mermaid
graph TD
    Browser["React SPA\n(Vite / CRA, port 3000)"]
    Flask["Flask REST API\n(port 5000)"]
    MySQL[(MySQL 8.x)]
    FS["Local File Storage\n(uploads/)"]
    External["Approved Job Sources\n(Naukri, LinkedIn, etc.)"]

    Browser -->|"HTTP/JSON (Axios)"| Flask
    Flask --> MySQL
    Flask --> FS
    Flask -->|"HTTP (ToS-compliant)"| External
```

**Runtime topology (single Windows machine):**

| Process | Technology | Port |
|---|---|---|
| Frontend dev server | React (CRA or Vite) | 3000 |
| Backend API | Flask (Waitress in prod) | 5000 |
| Database | MySQL 8.x | 3306 |

Flask uses `flask-cors` to allow requests from `localhost:3000`. All database access goes through SQLAlchemy with parameterized queries. File uploads are saved inside a configured `UPLOAD_DIR` path; the resolver checks that the final path is inside that directory before writing (path traversal protection).

### Request lifecycle

```mermaid
sequenceDiagram
    participant U as Browser
    participant F as Flask API
    participant DB as MySQL
    participant FS as File System

    U->>F: POST /api/resume/upload (multipart)
    F->>F: Validate MIME, extension, size, path
    F->>FS: Save file to uploads/
    F->>F: Resume_Processor extracts text
    F->>DB: INSERT resume record + raw text
    F-->>U: 200 { resume_id, session_token }

    U->>F: POST /api/profile/extract { resume_id }
    F->>DB: SELECT raw_text WHERE resume_id=?
    F->>F: Profile_Extractor runs rule-based extraction
    F->>DB: INSERT candidate_profile + skills + quals
    F-->>U: 200 { profile }
```

---

## Components and Interfaces

### Backend components (Flask Blueprints)

| Component | Blueprint prefix | Responsibility |
|---|---|---|
| `Resume_Processor` | `/api/resume` | File validation, text extraction, storage |
| `Profile_Extractor` | `/api/profile` | Rule-based field extraction, experience classification |
| `Career_Recommender` | `/api/career` | Path ranking by weighted skill overlap |
| `Match_Engine` | `/api/match` | Weighted alignment scoring (60/20/15/5) |
| `Job_Aggregator` | `/api/jobs` | Retrieves and caches listings from Approved_Sources |
| `Evidence_Engine` | `/api/evidence` | Evidence cards per missing skill |
| `Market_Pulse_Service` | `/api/pulse` | New postings count, active openings, layoff data |
| `Roadmap_Builder` | `/api/roadmap` | Dependency-ordered skill plan with free resources |
| `Guidance_Module` | `/api/guidance` | Outreach templates pre-populated from profile |

Each blueprint is a Python module under `backend/app/blueprints/`. Shared utilities (database session, config, validation helpers) live in `backend/app/utils/`.

### REST API endpoints

#### Resume upload
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/resume/upload` | Upload PDF/DOCX; returns `resume_id` |
| `GET` | `/api/resume/{resume_id}` | Retrieve resume metadata |
| `DELETE` | `/api/resume/{resume_id}` | Delete file + all linked data |

#### Profile
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/profile/extract` | Trigger extraction for a resume |
| `GET` | `/api/profile/{profile_id}` | Retrieve extracted profile |
| `PUT` | `/api/profile/{profile_id}` | Candidate corrects extracted fields |

#### Career recommendations
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/career/recommendations/{profile_id}` | Returns 3–5 ranked paths |
| `POST` | `/api/career/select` | Store selected Target_Role |

#### Match analysis
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/match/{profile_id}/{role_id}` | Compute & return alignment score |

#### Job discovery
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/jobs` | Listings with filters (role, city, mode, exp, qual) |
| `POST` | `/api/jobs/save` | Save a job to candidate favourites |
| `DELETE` | `/api/jobs/saved/{job_id}` | Remove saved job |

#### Evidence
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/evidence/skill/{skill_id}` | Evidence cards for a skill |

#### Market pulse
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/pulse/{role_id}` | New postings, active count, layoffs |

#### Roadmap
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/roadmap/{profile_id}/{role_id}` | Full dependency-ordered roadmap |
| `PUT` | `/api/roadmap/task/{task_id}/complete` | Mark task complete |

#### Guidance
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/guidance/templates/{profile_id}` | 4 pre-populated templates |
| `PUT` | `/api/guidance/template/{template_id}` | Save candidate edits |

#### Privacy
| Method | Path | Description |
|---|---|---|
| `DELETE` | `/api/data/{profile_id}` | Full data deletion with confirmation token |

### Frontend screens and components

```
src/
  pages/
    UploadPage.jsx          — Resume upload dropzone
    ProfileReviewPage.jsx   — Extracted fields, inline edit
    RecommendationsPage.jsx — 3–5 career path cards
    MatchAnalysisPage.jsx   — Alignment score, skill breakdown
    JobDiscoveryPage.jsx    — Filtered job listings
    EvidencePage.jsx        — Evidence cards per missing skill
    MarketPulsePage.jsx     — Posting counts, layoff table
    RoadmapPage.jsx         — Weekly plan, task checkboxes
    GuidancePage.jsx        — 4 editable templates
  components/
    FileUploader.jsx        — Drag-and-drop + file picker
    SkillTag.jsx            — Exact/Related/Missing badge
    AlignmentGauge.jsx      — Recharts radial gauge
    JobCard.jsx             — Job listing tile + verification badge
    EvidenceCard.jsx        — Collapsible "How do we know?" card
    RoadmapTask.jsx         — Task row with completion checkbox
    TemplateEditor.jsx      — Editable text area + copy button
    DisclaimerBanner.jsx    — Bias-free / guidance-only notice
  services/
    api.js                  — Axios instance with base URL + interceptors
  context/
    CandidateContext.jsx    — session profile_id, role_id, resume_id
```

State management uses React Context for the global session identifiers (`profile_id`, `role_id`, `resume_id`). Page-local state uses `useState` / `useEffect`. No Redux is needed given the linear flow.

---

## Data Models

### Entity-relationship overview

```mermaid
erDiagram
    resumes ||--o| candidate_profiles : "extracted from"
    candidate_profiles ||--o{ candidate_skills : "has"
    candidate_profiles ||--o{ qualifications : "has"
    candidate_profiles ||--o{ career_recommendations : "receives"
    career_roles ||--o{ role_skills : "requires"
    career_roles ||--o{ career_recommendations : "is recommended as"
    career_roles ||--o{ resume_match_results : "matched against"
    candidate_profiles ||--o{ resume_match_results : "produces"
    resume_match_results ||--o{ skill_match_details : "contains"
    career_roles ||--o{ job_listings : "has"
    job_listings ||--o{ job_skill_requirements : "requires"
    job_listings ||--o{ job_research_evidence : "supplies"
    skills ||--o{ candidate_skills : "referenced by"
    skills ||--o{ role_skills : "referenced by"
    skills ||--o{ job_skill_requirements : "referenced by"
    skills ||--o{ job_research_evidence : "evidenced by"
    candidate_profiles ||--o{ learning_roadmaps : "has"
    learning_roadmaps ||--o{ roadmap_tasks : "contains"
    candidate_profiles ||--o{ application_guidance : "has"
    candidate_profiles ||--o{ saved_jobs : "saves"
    job_listings ||--o{ saved_jobs : "saved as"
    career_roles ||--o{ market_pulse_updates : "tracked by"
```

### Table definitions

```sql
-- Core identity
CREATE TABLE resumes (
    resume_id       INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    original_name   VARCHAR(255)       NOT NULL,
    stored_path     VARCHAR(512)       NOT NULL,
    mime_type       VARCHAR(100)       NOT NULL,
    file_size_bytes INT UNSIGNED       NOT NULL,
    raw_text        LONGTEXT,
    uploaded_at     DATETIME           NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at      DATETIME
);

CREATE TABLE candidate_profiles (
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

CREATE TABLE qualifications (
    qual_id         INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profile_id      INT UNSIGNED NOT NULL,
    degree          VARCHAR(200),
    field_of_study  VARCHAR(200),
    institution     VARCHAR(300),
    graduation_year SMALLINT UNSIGNED,
    is_highest      TINYINT(1) NOT NULL DEFAULT 0,
    FOREIGN KEY (profile_id) REFERENCES candidate_profiles(profile_id)
);

-- Skills catalogue (shared)
CREATE TABLE skills (
    skill_id    INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    skill_name  VARCHAR(200) NOT NULL,
    category    VARCHAR(100),
    UNIQUE KEY uq_skill_name (skill_name)
);

CREATE TABLE candidate_skills (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profile_id  INT UNSIGNED NOT NULL,
    skill_id    INT UNSIGNED NOT NULL,
    source      ENUM('extracted','manual') NOT NULL DEFAULT 'extracted',
    FOREIGN KEY (profile_id) REFERENCES candidate_profiles(profile_id),
    FOREIGN KEY (skill_id)   REFERENCES skills(skill_id)
);

-- Career roles and recommendations
CREATE TABLE career_roles (
    role_id             INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    role_name           VARCHAR(200) NOT NULL,
    description         TEXT,
    min_qual_level      VARCHAR(100),
    UNIQUE KEY uq_role_name (role_name)
);

CREATE TABLE role_skills (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    role_id     INT UNSIGNED NOT NULL,
    skill_id    INT UNSIGNED NOT NULL,
    importance  ENUM('required','preferred') NOT NULL,
    FOREIGN KEY (role_id)  REFERENCES career_roles(role_id),
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id)
);

CREATE TABLE career_recommendations (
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

-- Match analysis
CREATE TABLE resume_match_results (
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

CREATE TABLE skill_match_details (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    match_id    INT UNSIGNED NOT NULL,
    skill_id    INT UNSIGNED NOT NULL,
    match_type  ENUM('Exact Match','Related Match','Missing') NOT NULL,
    importance  ENUM('required','preferred') NOT NULL,
    FOREIGN KEY (match_id) REFERENCES resume_match_results(match_id),
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id)
);

-- Job market
CREATE TABLE job_sources (
    source_id   INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    source_name VARCHAR(100) NOT NULL,
    base_url    VARCHAR(512) NOT NULL,
    is_active   TINYINT(1)   NOT NULL DEFAULT 1
);

CREATE TABLE job_listings (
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

CREATE TABLE job_skill_requirements (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    job_id      INT UNSIGNED NOT NULL,
    skill_id    INT UNSIGNED NOT NULL,
    importance  ENUM('required','preferred') NOT NULL,
    FOREIGN KEY (job_id)   REFERENCES job_listings(job_id),
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id)
);

CREATE TABLE job_research_evidence (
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

-- Market pulse
CREATE TABLE market_pulse_updates (
    pulse_id            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    role_id             INT UNSIGNED NOT NULL,
    new_postings_24h    INT UNSIGNED NOT NULL DEFAULT 0,
    active_openings     INT UNSIGNED NOT NULL DEFAULT 0,
    recorded_at         DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (role_id) REFERENCES career_roles(role_id)
);

CREATE TABLE layoff_announcements (
    layoff_id       INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    company_name    VARCHAR(300) NOT NULL,
    announced_date  DATE         NOT NULL,
    roles_affected  INT UNSIGNED,
    scope_desc      TEXT,
    source_url      VARCHAR(1024),
    confidence      ENUM('High','Medium','Low') NOT NULL,
    created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Roadmap
CREATE TABLE learning_roadmaps (
    roadmap_id  INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profile_id  INT UNSIGNED NOT NULL,
    role_id     INT UNSIGNED NOT NULL,
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (profile_id) REFERENCES candidate_profiles(profile_id),
    FOREIGN KEY (role_id)    REFERENCES career_roles(role_id)
);

CREATE TABLE roadmap_tasks (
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

-- Guidance
CREATE TABLE application_guidance (
    guidance_id     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profile_id      INT UNSIGNED NOT NULL,
    template_type   ENUM('linkedin_referral','recruiter_cold','job_application','follow_up') NOT NULL,
    template_text   TEXT NOT NULL,
    last_edited_at  DATETIME,
    FOREIGN KEY (profile_id) REFERENCES candidate_profiles(profile_id)
);

-- Saved jobs
CREATE TABLE saved_jobs (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profile_id  INT UNSIGNED NOT NULL,
    job_id      INT UNSIGNED NOT NULL,
    saved_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (profile_id) REFERENCES candidate_profiles(profile_id),
    FOREIGN KEY (job_id)     REFERENCES job_listings(job_id),
    UNIQUE KEY uq_saved (profile_id, job_id)
);
```

---

## Security Design

### File upload security

1. **Extension check**: The `Resume_Processor` verifies the file extension is `.pdf` or `.docx` before any further processing.
2. **MIME validation**: The file's actual MIME type is detected using `python-magic` (libmagic), independently of the filename. A PDF must have MIME `application/pdf`; a DOCX must have `application/vnd.openxmlformats-officedocument.wordprocessingml.document`. Mismatches are rejected.
3. **Size check**: Flask's `MAX_CONTENT_LENGTH` enforces 5 MB before the stream reaches application code.
4. **Path traversal protection**: The uploaded filename is passed through `werkzeug.utils.secure_filename` and the resolved absolute path is checked with `os.path.abspath` to confirm it falls under `UPLOAD_DIR`.

### Database security

- All queries use SQLAlchemy's parameterized ORM or `text()` with bound parameters — no string interpolation into SQL.
- The MySQL user used by Flask has only `SELECT`, `INSERT`, `UPDATE`, `DELETE` on the `careerpath` schema — no `DROP`, `CREATE`, or `GRANT`.

### Credential management

- Database URL, secret key, and any source-access tokens are read from environment variables via `python-dotenv` (`.env` file, excluded from version control via `.gitignore`).
- Flask's `SECRET_KEY` is a randomly generated 32-byte hex string set at setup time.

### Error handling and information leakage

- Flask's `app.config['PROPAGATE_EXCEPTIONS'] = False` in production mode.
- A global error handler returns a generic `{"error": "An unexpected error occurred"}` JSON response for 500-level errors while logging the full traceback to a rotating file log using Python's `logging` module.
- CORS is restricted to `http://localhost:3000` using `flask-cors`.

---

## Error Handling

| Scenario | Backend response | Frontend behaviour |
|---|---|---|
| File wrong format | 400 `{"error": "Unsupported file type. Upload PDF or DOCX only."}` | Toast error, upload form stays open |
| File > 5 MB | 413 `{"error": "File exceeds the 5 MB limit."}` | Toast error |
| Path traversal attempt | 400 `{"error": "Invalid file path."}` | Toast error |
| MIME mismatch | 400 `{"error": "File content does not match declared type."}` | Toast error |
| Profile field missing | 200, field value is `null` | Show blank field with "Add manually" prompt |
| Job source unavailable | 200, `source_status` array lists unavailable sources | Yellow banner lists affected sources + last refresh timestamp |
| No evidence for skill | 200, `evidence: []` | "No job description evidence currently available for this skill." |
| No layoff data | 200, `layoffs: []` | "No recent layoff announcements are recorded." |
| Deletion fails | 500 `{"error": "Deletion failed. Your data has been retained."}` | Error message, data unchanged |
| Generic server error | 500 `{"error": "An unexpected error occurred."}` | Friendly error message, no stack trace |

---

## Data Flow — Core User Journey

```mermaid
flowchart TD
    A[Candidate uploads resume] --> B[Resume_Processor: validate + extract text]
    B --> C[Store resume in DB]
    C --> D[Profile_Extractor: rule-based extraction]
    D --> E[Candidate reviews + corrects profile]
    E --> F[Career_Recommender: rank 3–5 paths]
    F --> G[Candidate selects Target_Role]
    G --> H[Match_Engine: 60/20/15/5 weighted score]
    H --> I[Display Exact/Related/Missing skills]
    I --> J[Job_Aggregator: fetch Approved_Sources listings]
    J --> K[Display filtered job listings]
    K --> L[Evidence_Engine: evidence cards per missing skill]
    L --> M[Market_Pulse_Service: postings + layoffs]
    M --> N[Roadmap_Builder: dependency-ordered weekly plan]
    N --> O[Guidance_Module: pre-populated templates]
    O --> P[Candidate copies template text to clipboard]
```

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

---

### Property 1: File format and extension gate

*For any* uploaded file, the Resume_Processor SHALL accept it if and only if its extension is `.pdf` or `.docx`. Any other extension must be rejected with a descriptive error, and no processing shall occur on the rejected file.

**Validates: Requirements 1.1, 1.2, 1.4**

---

### Property 2: File size boundary enforcement

*For any* uploaded file, the Resume_Processor SHALL accept it if its byte size is ≤ 5,242,880 (5 MB) and reject it with a descriptive error if its byte size exceeds that limit. No processing shall occur on a rejected file.

**Validates: Requirements 1.3, 1.4**

---

### Property 3: Path traversal rejection

*For any* filename string submitted as an upload, if the resolved absolute path of `UPLOAD_DIR / secure_filename(filename)` falls outside `UPLOAD_DIR`, the Resume_Processor SHALL reject the upload. This must hold for all filename inputs including those containing `../`, `..\\`, absolute path prefixes, or encoded variants.

**Validates: Requirements 1.5**

---

### Property 4: Resume round-trip storage

*For any* valid PDF or DOCX file containing known text content, uploading that file and then retrieving the stored resume record must produce a `raw_text` value that contains the known text content.

**Validates: Requirements 1.6**

---

### Property 5: Experience level classification

*For any* non-negative integer representing total months of work experience, the Profile_Extractor must classify it as exactly one of the three levels: months ∈ [0, 12] → "Fresher"; months ∈ (12, 36] → "Limited Experience"; months > 36 → "Experienced". No value may produce a classification outside these three, and the boundary values (0, 12, 13, 36, 37) must be classified correctly.

**Validates: Requirements 2.2**

---

### Property 6: Profile field extraction completeness

*For any* synthetic resume text that contains known values for name, email, phone, qualification, field of study, graduation year, skills, and location, the Profile_Extractor must return a structured profile where each of those known values appears in the corresponding extracted field.

**Validates: Requirements 2.1**

---

### Property 7: Profile correction round-trip

*For any* profile field and any corrected value submitted via PUT `/api/profile/{id}`, a subsequent GET of the same profile must return that corrected value in the corresponding field, with no other fields changed.

**Validates: Requirements 2.4**

---

### Property 8: Recommendation count invariant

*For any* complete candidate profile, the Career_Recommender must return a list of between 3 and 5 recommendations inclusive. No profile may produce fewer than 3 or more than 5 recommendations.

**Validates: Requirements 3.1**

---

### Property 9: Recommendation completeness and sort order

*For any* complete candidate profile, every recommendation in the returned list must have a non-empty `reason_text` and an `alignment_pct` in the range [0.00, 100.00]. The list must be sorted in descending order by `alignment_pct`, with the highest-alignment path first.

**Validates: Requirements 3.3, 3.4, 3.7**

---

### Property 10: Bias-free scoring invariant

*For any* two candidate profiles that are identical in skills, qualifications, certifications, project descriptions, and years of experience but differ in any protected characteristic (name, implied gender, implied age, location, or photo reference), the Match_Engine must produce identical `overall_score`, `req_skills_score`, `pref_skills_score`, `project_score`, and `education_score` values for the same target role.

**Validates: Requirements 11.1**

---

### Property 11: Weighted alignment score formula

*For any* set of component scores (s_req, s_pref, s_proj, s_edu) each in [0, 100], the Match_Engine's computed `overall_score` must equal `0.60 * s_req + 0.20 * s_pref + 0.15 * s_proj + 0.05 * s_edu`, rounded to two decimal places.

**Validates: Requirements 4.2**

---

### Property 12: Skill classification partition

*For any* (candidate profile, target role) pair, the Match_Engine must classify every role skill into exactly one of "Exact Match", "Related Match", or "Missing". The union of the three sets must equal the complete set of role skills, the three sets must be pairwise disjoint, and every classified skill must reference a roadmap link when its classification is "Missing".

**Validates: Requirements 4.3, 4.4, 4.8**

---

### Property 13: Qualification classification

*For any* (candidate qualification level, role education requirement) pair, the Match_Engine must return exactly one of "Meets", "Partially Meets", or "Does Not Meet". The classification must be exhaustive — no input combination may produce a null or unrecognized value.

**Validates: Requirements 4.7**

---

### Property 14: Job listing city filter constraint

*For any* call to the job listings endpoint, every listing in the response must have its `city` value in the set {Bengaluru, Hyderabad, Chennai, Mysuru, Mangaluru, Kochi, Coimbatore, Mumbai, Pune, Remote/WFH}. No listing for any other city may appear in the response.

**Validates: Requirements 5.2**

---

### Property 15: Job listing completeness

*For any* job listing record, the rendered response object must contain non-null values for: `job_title`, `company_name`, `city`, `work_mode`, `exp_required_min`, `qual_requirement`, `source_name`, `verification_label`, and `source_url`. No field may be absent from any returned listing.

**Validates: Requirements 5.3, 5.8**

---

### Property 16: Job listing filter correctness

*For any* filter combination applied to the job listings endpoint (role, city, work mode, experience level, qualification level), every listing in the response must satisfy every applied filter predicate. No listing that fails any active filter may appear in the response.

**Validates: Requirements 5.4**

---

### Property 17: Verification label age rule

*For any* job listing, its `verification_label` must be "Stale" if `retrieved_at` is more than 48 hours before the current timestamp, and must be one of "Verified" or "Unverified" if `retrieved_at` is within 48 hours. The label must always be one of the three valid values.

**Validates: Requirements 5.5**

---

### Property 18: Evidence completeness and no fabrication

*For any* missing skill that has evidence records in the database, the Evidence_Engine must return at least one evidence card, and each card must contain non-null values for: `company_name`, `job_title`, `city`, `exp_requirement`, `exact_skill_text`, `importance`, `source_url`, and `collected_at`. For any missing skill with no evidence records, the response must return an empty list and a notice message — never fabricated entries.

**Validates: Requirements 6.1, 6.2, 6.4**

---

### Property 19: Evidence count accuracy

*For any* skill, the `analyzed_count` value returned by the Evidence_Engine must equal the actual count of `job_research_evidence` rows for that skill in the database.

**Validates: Requirements 6.5**

---

### Property 20: Market pulse count accuracy

*For any* target role, the `new_postings_24h` value returned by the Market_Pulse_Service must equal the count of job listings for that role with `retrieved_at` within the past 24 hours, and `active_openings` must equal the total count of non-stale listings for that role.

**Validates: Requirements 7.1, 7.2**

---

### Property 21: Layoff announcement age filter

*For any* call to the market pulse endpoint, every layoff announcement in the response must have `announced_date` ≥ (current date − 90 days). No announcement older than 90 days may appear in any response. Each returned announcement must contain non-null values for: `company_name`, `announced_date`, `roles_affected`, `scope_desc`, `source_url`, and `confidence`.

**Validates: Requirements 7.3, 7.4, 7.5**

---

### Property 22: Roadmap completeness

*For any* (candidate profile, target role) pair with N missing skills, the Roadmap_Builder must return a roadmap with exactly N entries. Each entry must contain a non-empty `learning_path_description`, at least one `practical_exercise`, at least one `mini_project`, a positive `estimated_weeks`, and at least one learning resource with `resource_is_free = true` and a non-null `resource_url`.

**Validates: Requirements 8.1, 8.2, 8.6**

---

### Property 23: Roadmap topological order

*For any* generated roadmap, the sequence of roadmap entries must be a valid topological ordering of the skill dependency graph — no skill may appear before any of its declared prerequisites.

**Validates: Requirements 8.3**

---

### Property 24: Weekly action plan task count

*For any* generated roadmap, every distinct `week_number` in the roadmap's tasks must have between 3 and 5 tasks assigned to it. No week may have fewer than 3 or more than 5 tasks.

**Validates: Requirements 8.4**

---

### Property 25: Task completion round-trip

*For any* roadmap task, marking it complete via PUT and then retrieving the roadmap must return that task with `is_completed = true` and a non-null `completed_at` timestamp. When all tasks for a given skill are marked complete, the skill's status must be "Completed" in the profile progress view.

**Validates: Requirements 8.5, 8.7**

---

### Property 26: Template completeness and pre-population

*For any* candidate profile, the Guidance_Module must return exactly 4 templates covering all four scenario types: `linkedin_referral`, `recruiter_cold`, `job_application`, `follow_up`. Each template's `template_text` must contain the candidate's name, target role name, and at least one of their skills.

**Validates: Requirements 9.1, 9.2**

---

### Property 27: Template edit round-trip

*For any* template and any edited text submitted via PUT, a subsequent GET of the guidance templates must return that template with `template_text` equal to the submitted edited text.

**Validates: Requirements 9.3**

---

### Property 28: Full data deletion invariant

*For any* candidate profile that has associated resumes, qualifications, skills, recommendations, match results, and roadmap tasks, confirming data deletion must result in zero rows returned across all 8 associated tables when queried by that `profile_id`. The uploaded resume file must also be absent from the filesystem.

**Validates: Requirements 10.2**

---

### Property 29: Deletion failure data preservation

*For any* deletion attempt that encounters a database error (simulated via mock), the data in all associated tables must remain unchanged after the failed deletion, and the response must include an error message rather than a success message.

**Validates: Requirements 10.5**

---

### Property 30: MIME type mismatch rejection

*For any* file whose actual binary content's detected MIME type does not match the expected MIME type for its declared extension (e.g., a JPEG file submitted with a `.pdf` extension), the Resume_Processor must reject the file with a descriptive error message, independent of the filename.

**Validates: Requirements 12.4**

---

### Property 31: Input sanitization

*For any* input submitted to any API endpoint (file upload, query parameter, or form field), including inputs that contain SQL injection patterns, XSS strings, or path traversal sequences, the value stored in the database must be the sanitized form and must not be executed as code or query logic.

**Validates: Requirements 12.2**

---

### Property 32: No stack traces in error responses

*For any* server-side error condition triggered during request processing, the HTTP response body returned to the client must not contain Python stack trace strings, internal file paths, module names, or line numbers. The response must contain only a generic user-facing error message.

**Validates: Requirements 12.5**

---

## Testing Strategy

### Approach

The testing strategy uses two complementary layers:

1. **Property-based tests** — verify universal invariants across randomly generated inputs (properties 1–32 above)
2. **Example-based unit and integration tests** — verify specific scenarios, edge cases, and external integration points

### Property-based testing

**Library**: [`hypothesis`](https://hypothesis.readthedocs.io/) (Python) for backend properties; [`fast-check`](https://fast-check.io/) (JavaScript) for frontend rendering properties.

Each property test must run a minimum of 100 iterations. Tests are tagged with the property they validate.

Tag format: `# Feature: careerpath, Property {N}: {short property title}`

**Example (Python / Hypothesis):**

```python
# Feature: careerpath, Property 5: Experience level classification
@given(st.integers(min_value=0, max_value=600))
@settings(max_examples=500)
def test_experience_level_classification(months):
    result = classify_experience(months)
    if months <= 12:
        assert result == "Fresher"
    elif months <= 36:
        assert result == "Limited Experience"
    else:
        assert result == "Experienced"
```

**Properties suited for Hypothesis generators:**

| Property | Generator strategy |
|---|---|
| 1–3 (file validation) | `st.binary()` for content, `st.text()` for filenames |
| 5 (experience classification) | `st.integers(min_value=0)` |
| 11 (weighted score formula) | `st.floats(min_value=0, max_value=100)` × 4 |
| 10 (bias-free scoring) | `st.fixed_dictionaries` with same skills, different names |
| 16 (filter correctness) | `st.lists` of job records + random filter combinations |
| 17 (verification label) | `st.datetimes` for `retrieved_at` values |
| 23 (topological order) | `st.lists` of skills with declared dependency edges |
| 24 (weekly task count) | Full roadmap generation with varied skill counts |

### Example-based unit tests

Focus areas:
- Resume upload: one test per error code (wrong format, oversized, MIME mismatch, path traversal)
- Experience classification: boundary values (0, 12, 13, 36, 37 months)
- Weighted score: known inputs with hand-verified expected outputs
- Deletion: success path and failure path (mocked DB error)
- Job listing filters: each filter type individually with a small fixture dataset
- Market pulse: empty layoffs → "no announcements" message; source unavailable → notice with timestamp
- Guidance templates: selection → one per template type with known profile data

### Integration tests

These test external wiring with 1–3 representative examples:
- Job_Aggregator retrieving from each Approved_Source (or mocked equivalent) and correctly storing `source_id`
- Verification label assigned correctly when `retrieved_at` is exactly 48 hours old
- Full deletion cascade across all 8 tables

### Frontend tests

**Library**: React Testing Library + Jest (or Vitest)

- `DisclaimerBanner` renders on both MatchAnalysisPage and RecommendationsPage
- `JobCard` renders all 8 required fields for any job listing object
- `EvidenceCard` renders "How do we know?" expandable section
- `TemplateEditor` copy-to-clipboard button does not trigger any network request

### Not covered by property tests

The following are verified by smoke tests or static analysis:
- Credentials not hard-coded in source (grep / regex scan)
- Parameterized queries used throughout (code review)
- No SMTP/messaging API calls in Guidance_Module (static analysis)
- Disclaimer text present on target screens (snapshot test)
- "Delete My Data" button present on profile screen (snapshot test)

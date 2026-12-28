# Requirements Document

## Introduction

CareerPath is a Fresher Career Intelligence and Job Readiness Guide that helps recent graduates and early-career candidates understand their career options, assess their readiness for target roles, discover real job openings in Indian cities, and build a personalized plan to close skill gaps. It is not a job portal — it provides intelligence, guidance, and actionable next steps. The system runs locally on Windows using a React.js frontend and a Python/Flask backend with a MySQL 8.x database.

The system guides a user through eight sequential stages: resume upload and profile extraction, career pathway recommendations, resume-to-role match analysis, job market discovery, job description research evidence, job market pulse, personalized skill development roadmap, and job application and referral guidance.

## Glossary

- **System**: The CareerPath application as a whole.
- **Candidate**: A fresher, limited-experience, or early-career user interacting with the system.
- **Resume_Processor**: The backend component responsible for parsing uploaded resume files.
- **Profile_Extractor**: The backend component that extracts structured fields from parsed resume text.
- **Career_Recommender**: The backend component that suggests career paths based on candidate profile data.
- **Match_Engine**: The backend component that computes the alignment score between a candidate profile and a target role.
- **Job_Aggregator**: The backend component that retrieves and stores job listing data from approved external sources.
- **Evidence_Engine**: The backend component that collects and presents job description research evidence for each recommended skill.
- **Market_Pulse_Service**: The backend component that tracks and presents current job market activity and layoff announcements.
- **Roadmap_Builder**: The backend component that generates a personalized skill development roadmap for a selected target role.
- **Guidance_Module**: The backend component that provides job application and recruiter outreach templates and guidance.
- **Alignment_Score**: A percentage (0–100) representing how well a candidate profile matches a target role's required and preferred skills, project evidence, and qualification. It is not a hiring probability.
- **Fresher**: A candidate with no prior full-time work experience or less than one year of experience.
- **Target_Role**: The specific career role a candidate has selected to pursue.
- **Approved_Sources**: Job listing platforms whose terms of service permit data retrieval: Naukri, LinkedIn Jobs, Indeed India, Foundit, Internshala, Wellfound, and NCS.
- **Verification_Label**: A UI indicator that marks a job listing as verified against its source, unverified, or stale.
- **Missing_Skill**: A skill present in a role's required or preferred skill set that is absent from a candidate's extracted skill list.
- **Learning_Resource**: A free, publicly accessible learning material (course, documentation, tutorial, or video) linked in a roadmap task.
- **Weekly_Action_Plan**: A list of three to five concrete tasks assigned to a specific week within a learning roadmap.

---

## Requirements

---

### Requirement 1: Resume Upload

**User Story:** As a fresher, I want to upload my resume in PDF or DOCX format, so that the system can extract my profile information without manual data entry.

#### Acceptance Criteria

1. THE Resume_Processor SHALL accept file uploads in PDF and DOCX formats only.
2. WHEN a file is uploaded, THE Resume_Processor SHALL validate that the file extension is `.pdf` or `.docx` before processing.
3. WHEN a file is uploaded, THE Resume_Processor SHALL validate that the file size does not exceed 5 MB.
4. IF a file fails format or size validation, THEN THE Resume_Processor SHALL return a descriptive error message stating the reason for rejection without processing the file.
5. THE Resume_Processor SHALL reject any file whose resolved path falls outside the designated upload directory, preventing path traversal attacks.
6. WHEN a valid file is uploaded, THE Resume_Processor SHALL extract the raw text content and store it associated with the authenticated session.
7. THE Resume_Processor SHALL support PDF files parsed using PyMuPDF or pdfplumber and DOCX files parsed using python-docx.

---

### Requirement 2: Profile Extraction

**User Story:** As a fresher, I want the system to extract my name, contact details, education, skills, projects, certifications, and experience from my resume, so that I can review and correct the extracted information.

#### Acceptance Criteria

1. WHEN resume text is successfully extracted, THE Profile_Extractor SHALL identify and store the candidate's full name, email address, phone number, highest qualification, field of study, graduation year, skills, project titles and descriptions, certifications, work experience entries, and location.
2. THE Profile_Extractor SHALL classify each candidate as one of three experience levels: "Fresher" (zero to one year), "Limited Experience" (one to three years), or "Experienced" (more than three years), based on extracted work experience data.
3. WHEN extraction is complete, THE System SHALL display all extracted fields to the candidate on a profile review screen.
4. WHEN a candidate corrects an extracted field, THE System SHALL update the stored profile with the corrected value before proceeding to career recommendations.
5. IF the Profile_Extractor cannot extract a required field, THEN THE System SHALL display that field as blank and prompt the candidate to fill it in manually.
6. THE Profile_Extractor SHALL use rule-based extraction without relying on external AI or paid API services.

---

### Requirement 3: Career Pathway Recommendations

**User Story:** As a fresher, I want to receive three to five career path suggestions based on my extracted profile, so that I can make an informed choice about which direction to pursue.

#### Acceptance Criteria

1. WHEN a candidate's profile is complete, THE Career_Recommender SHALL generate between three and five career path recommendations.
2. THE Career_Recommender SHALL base recommendations on the candidate's highest qualification, field of study, extracted skills, and project descriptions.
3. FOR EACH recommended career path, THE Career_Recommender SHALL display a reason explaining why the path is suggested for that candidate.
4. FOR EACH recommended career path, THE Career_Recommender SHALL display an alignment percentage between the candidate's current profile and the role's requirements.
5. THE Career_Recommender SHALL NOT use the alignment percentage to imply hiring probability or guarantee of employment.
6. WHEN a candidate selects a career path as their Target_Role, THE System SHALL store the selection and proceed to the resume-to-role match analysis screen.
7. THE Career_Recommender SHALL present the career path options in a ranked order, with the highest-alignment path listed first.

---

### Requirement 4: Resume-to-Role Match Analysis

**User Story:** As a fresher, I want to see a detailed breakdown of how well my resume matches my chosen career role, so that I understand exactly where I stand and what I need to improve.

#### Acceptance Criteria

1. WHEN a Target_Role is selected, THE Match_Engine SHALL compute an overall Alignment_Score for the candidate against that role.
2. THE Match_Engine SHALL compute the Alignment_Score using a weighted formula: required skills contribute 60%, preferred skills contribute 20%, project evidence contributes 15%, and education alignment contributes 5%.
3. THE Match_Engine SHALL categorize each role skill as "Exact Match", "Related Match", or "Missing" based on comparison with the candidate's extracted skills.
4. THE Match_Engine SHALL display the list of exact-match skills, related-match skills, and missing skills separately on the match analysis screen.
5. THE System SHALL display the scoring weights (60% / 20% / 15% / 5%) to the candidate alongside the Alignment_Score so the scoring methodology is transparent.
6. THE Match_Engine SHALL identify project evidence by matching project descriptions against required skills and display the matched evidence on the analysis screen.
7. THE Match_Engine SHALL display the candidate's qualification and indicate whether it meets, partially meets, or does not meet the role's education requirement.
8. WHEN a candidate views match analysis results, THE System SHALL provide a link to the skill development roadmap for the identified Missing_Skills.

---

### Requirement 5: Job Market Discovery

**User Story:** As a fresher, I want to see current job openings for my target role across Indian cities and remote options, so that I know where real opportunities exist.

#### Acceptance Criteria

1. WHEN a Target_Role is selected, THE Job_Aggregator SHALL retrieve job listings relevant to that role from Approved_Sources.
2. THE Job_Aggregator SHALL retrieve listings for the following locations: Bengaluru, Hyderabad, Chennai, Mysuru, Mangaluru, Kochi, Coimbatore, Mumbai, Pune, and Remote/WFH.
3. FOR EACH job listing, THE System SHALL display the job title, company name, location, work mode (on-site, hybrid, or remote), experience requirement, qualification requirement, source platform name, and a Verification_Label.
4. THE System SHALL provide filters for role, city, work mode, experience level, and qualification level on the job listings screen.
5. THE Job_Aggregator SHALL attach a Verification_Label to each listing indicating one of: "Verified" (retrieved and confirmed from source within the past 48 hours), "Unverified" (source URL not confirmed), or "Stale" (not refreshed within 48 hours).
6. THE Job_Aggregator SHALL retrieve data only from Approved_Sources using access methods that comply with each source's terms of service.
7. IF a source is unavailable or rate-limited, THEN THE Job_Aggregator SHALL display a clear notice stating which source is unavailable and when data was last refreshed, without displaying fabricated listings.
8. THE System SHALL display a source URL or deep link for each job listing so the candidate can verify the listing independently.

---

### Requirement 6: Job Description Research Evidence

**User Story:** As a fresher, I want to see evidence from real job descriptions that confirms why a recommended skill is important, so that I trust the guidance and prioritize learning effectively.

#### Acceptance Criteria

1. FOR EACH Missing_Skill in a candidate's match analysis, THE Evidence_Engine SHALL display at least one evidence card sourced from a real job description.
2. FOR EACH evidence card, THE System SHALL display: company name, job title, city, experience requirement, the exact skill text from the job description, whether the skill was listed as required or preferred, the source URL, and the date the job description was collected.
3. THE Evidence_Engine SHALL display an expandable "How do we know?" section on the evidence screen explaining the data collection methodology.
4. THE Evidence_Engine SHALL NOT fabricate or infer evidence. WHEN no evidence exists for a skill, THE Evidence_Engine SHALL display a notice stating that no job description evidence is currently available for that skill.
5. THE System SHALL display the total number of job descriptions analyzed to derive skill frequency data for each Missing_Skill.

---

### Requirement 7: Job Market Pulse

**User Story:** As a fresher, I want a summary of current job market activity, so that I can understand the broader hiring environment before I begin applying.

#### Acceptance Criteria

1. THE Market_Pulse_Service SHALL display the number of new job postings detected within the past 24 hours for the candidate's Target_Role.
2. THE Market_Pulse_Service SHALL display the total count of active job openings currently tracked for the candidate's Target_Role.
3. THE Market_Pulse_Service SHALL display layoff announcements relevant to the technology sector, including: company name, announcement date, number of roles affected, scope description, source URL, and a confidence level (High, Medium, or Low).
4. THE Market_Pulse_Service SHALL source layoff announcements only from published news articles or official company statements and SHALL display the source URL alongside each announcement.
5. THE Market_Pulse_Service SHALL NOT display layoff announcements older than 90 days.
6. IF no layoff announcements are available, THEN THE Market_Pulse_Service SHALL display a message stating that no recent layoff announcements are recorded, rather than displaying an empty section without explanation.
7. THE Market_Pulse_Service SHALL NOT fabricate market data. WHEN live data is unavailable, THE Market_Pulse_Service SHALL display the timestamp of the last successful data refresh.

---

### Requirement 8: Personalized Skill Development Roadmap

**User Story:** As a fresher, I want a step-by-step learning plan for the skills I'm missing, so that I know exactly what to study and in what order to become job-ready.

#### Acceptance Criteria

1. WHEN a Target_Role is confirmed, THE Roadmap_Builder SHALL generate a personalized roadmap containing one entry per Missing_Skill identified by the Match_Engine.
2. FOR EACH Missing_Skill, THE Roadmap_Builder SHALL provide: a learning path description, at least one practical exercise, at least one suggested mini-project, an estimated time-to-learn in weeks, and at least one free Learning_Resource with a URL.
3. THE Roadmap_Builder SHALL sequence roadmap entries in learning-dependency order, placing foundational skills before advanced ones.
4. THE Roadmap_Builder SHALL generate a Weekly_Action_Plan containing three to five tasks per week for the duration of the roadmap.
5. THE System SHALL allow a candidate to mark individual roadmap tasks as complete, and SHALL persist completion status across sessions.
6. THE Roadmap_Builder SHALL NOT recommend paid resources as the primary resource for any skill. Free resources MUST be listed first.
7. WHEN a candidate completes all tasks for a Missing_Skill, THE System SHALL update the skill's status to "Completed" and reflect this in the candidate's profile progress view.

---

### Requirement 9: Job Application and Recruiter Outreach Guidance

**User Story:** As a fresher, I want ready-to-use message templates and step-by-step guidance for approaching recruiters and applying to jobs, so that I can reach out confidently without not knowing what to say.

#### Acceptance Criteria

1. THE Guidance_Module SHALL provide editable message templates for the following four outreach scenarios: LinkedIn referral request, recruiter cold outreach, job application email, and follow-up message after application.
2. FOR EACH template, THE System SHALL pre-populate fields using the candidate's extracted profile data, including name, Target_Role, and relevant skills.
3. WHEN a candidate edits a template, THE System SHALL save the edited version for that candidate's session and display the saved version on subsequent visits to the guidance screen.
4. THE Guidance_Module SHALL provide step-by-step written guidance on how to identify target companies, locate relevant recruiters on LinkedIn, request referrals, and follow up after submitting an application.
5. THE Guidance_Module SHALL NOT send any messages on behalf of the candidate. THE System SHALL allow the candidate to copy the final message text to their clipboard only.

---

### Requirement 10: Resume Data Privacy and Deletion

**User Story:** As a fresher, I want the option to delete my uploaded resume and extracted profile data, so that my personal information is not retained without my consent.

#### Acceptance Criteria

1. THE System SHALL provide a clearly labeled "Delete My Data" option accessible from the candidate's profile screen.
2. WHEN a candidate confirms data deletion, THE System SHALL permanently remove the uploaded resume file, all extracted profile fields, career recommendations, match results, and roadmap progress from the database.
3. THE System SHALL request explicit confirmation from the candidate before executing deletion, displaying a warning that the action is irreversible.
4. WHEN deletion is complete, THE System SHALL redirect the candidate to the resume upload screen and display a confirmation message.
5. IF deletion fails due to a system error, THEN THE System SHALL display an error message and retain the data until deletion succeeds, without silently discarding the deletion request.

---

### Requirement 11: Bias-Free and Guidance-Only Scoring

**User Story:** As a fresher, I want the system's scoring and recommendations to be based solely on skills, qualifications, and projects, so that I am not disadvantaged by factors unrelated to my professional ability.

#### Acceptance Criteria

1. THE Match_Engine SHALL compute all scores and recommendations using only: extracted skills, project descriptions, qualifications, certifications, and years of experience. THE Match_Engine SHALL NOT use gender, religion, caste, race, age, name, photo, or any protected characteristic as an input to scoring.
2. THE System SHALL display a clear disclaimer on the match analysis and career recommendation screens stating that scores represent skill alignment only and are not hiring predictions or guarantees of employment.
3. THE System SHALL NOT make or display any automatic hiring decisions or recommendations to employers. All outputs SHALL be advisory guidance for the candidate only.

---

### Requirement 12: Security and Credential Management

**User Story:** As a system operator, I want all credentials and sensitive configuration values stored in environment variables, so that secrets are never exposed in source code or logs.

#### Acceptance Criteria

1. THE System SHALL store all database credentials, API keys, and external service tokens in environment variables and SHALL NOT hard-code these values in source files.
2. THE System SHALL validate and sanitize all file upload inputs, all query parameters, and all form fields before processing or storing them.
3. THE System SHALL use parameterized queries for all database interactions to prevent SQL injection.
4. THE Resume_Processor SHALL reject any file whose MIME type does not match the declared file extension, independent of the file name.
5. WHEN a system error occurs, THE System SHALL log the error details to a server-side log file and SHALL NOT expose stack traces or internal error messages to the candidate-facing UI.

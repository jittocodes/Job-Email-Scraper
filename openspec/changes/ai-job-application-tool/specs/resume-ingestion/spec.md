## ADDED Requirements

### Requirement: Resume file upload
The system SHALL accept resume file uploads in PDF and DOCX formats. Files larger than 5MB SHALL be rejected with a clear error message. The system SHALL display the uploaded filename and file size after a successful upload.

#### Scenario: Successful PDF upload
- **WHEN** a user uploads a valid PDF resume file under 5MB
- **THEN** the system accepts the file, extracts raw text, and confirms the upload with filename displayed

#### Scenario: Successful DOCX upload
- **WHEN** a user uploads a valid DOCX resume file under 5MB
- **THEN** the system accepts the file, extracts raw text, and confirms the upload with filename displayed

#### Scenario: Oversized file rejected
- **WHEN** a user uploads a file exceeding 5MB
- **THEN** the system rejects the upload and displays "File too large. Maximum size is 5MB."

#### Scenario: Unsupported file type rejected
- **WHEN** a user uploads a file that is not PDF or DOCX
- **THEN** the system rejects the upload and displays "Unsupported file type. Please upload a PDF or DOCX file."

---

### Requirement: AI-powered profile extraction
The system SHALL use OpenAI GPT-4o to extract a structured profile from the raw resume text. The extracted profile SHALL include: technical skills list, inferred job titles (current and target), total years of professional experience, most recent job title, and a 2-3 sentence professional summary.

#### Scenario: Profile extracted successfully
- **WHEN** a valid resume is uploaded and raw text is extracted
- **THEN** GPT-4o returns a structured JSON profile with skills, titles, experience years, and summary within 15 seconds

#### Scenario: Skills list is non-empty
- **WHEN** the resume contains recognizable technical skills (e.g., Python, SQL, Spark, Airflow)
- **THEN** the extracted skills list contains at least 5 items

#### Scenario: GPT-4o API failure handled gracefully
- **WHEN** the OpenAI API returns an error during extraction
- **THEN** the system displays "Profile extraction failed. Please try again." and does not store a partial profile

---

### Requirement: Profile persistence
The system SHALL persist the extracted resume profile (raw text + structured JSON) in the `resumes` table in PostgreSQL, linked to the default user. On subsequent visits, the most recently uploaded resume profile SHALL be pre-loaded automatically without re-uploading.

#### Scenario: Profile saved after extraction
- **WHEN** GPT-4o successfully extracts a profile
- **THEN** both the raw resume text and structured JSON are saved to the `resumes` table with a timestamp

#### Scenario: Latest profile pre-loaded on return
- **WHEN** a user navigates to the Profile page and a previous resume exists in the DB
- **THEN** the most recent profile is displayed without requiring a new upload

#### Scenario: New upload replaces active profile
- **WHEN** a user uploads a new resume while a previous one exists
- **THEN** the new profile becomes the active profile used for all job searches and email drafts

---

### Requirement: Profile review and display
The system SHALL display the extracted profile in a readable format on the Profile page, showing the skills grid, inferred job titles, years of experience, and professional summary. The user SHALL be able to see this before triggering a job search.

#### Scenario: Skills grid rendered
- **WHEN** a profile has been extracted and saved
- **THEN** the Profile page renders all skills as individual tags/chips in a grid layout

#### Scenario: Profile visible before search
- **WHEN** a user navigates to the Job Search page without an active profile
- **THEN** the system redirects or prompts the user to upload a resume first

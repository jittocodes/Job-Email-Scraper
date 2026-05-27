## ADDED Requirements

### Requirement: Job-linked cold email draft generation
The system SHALL generate a personalized cold email draft using OpenAI GPT-4o when a user clicks "Draft Email" on a contact card that was reached via the "Find HR →" path from a job result. The draft SHALL incorporate: the user's resume profile (skills, titles, summary), the specific job title and description, and the HR contact's name and title.

#### Scenario: Draft generated with job context
- **WHEN** a user clicks "Draft Email" from a contact card reached via a job result
- **THEN** GPT-4o generates a draft email with a subject line and body that references the specific role, the user's relevant skills, and addresses the HR contact by name

#### Scenario: Draft references specific role
- **WHEN** a job-linked draft is generated
- **THEN** the email body mentions the job title and company name from the linked job result

#### Scenario: Draft personalized to HR contact
- **WHEN** a job-linked draft is generated
- **THEN** the salutation uses the HR contact's first name

---

### Requirement: Direct (non-job-linked) cold email draft generation
The system SHALL generate a cold email draft when a user clicks "Draft Email" from a contact card reached via manual company search (no job context). The draft SHALL be an "open application" style email based solely on the user's resume profile and the HR contact's name and company.

#### Scenario: Draft generated without job context
- **WHEN** a user clicks "Draft Email" from a contact card found via manual company search
- **THEN** GPT-4o generates an open-application style draft that highlights the user's skills and expresses interest in relevant opportunities at the company

#### Scenario: Draft quality note shown for direct mails
- **WHEN** a draft is generated without a linked job description
- **THEN** the UI displays an informational note: "This draft is based on your profile only — no specific job description was used."

---

### Requirement: Draft display and editability
The system SHALL display the generated draft (subject line + email body) in an editable text area on the Cold Mail page. The user SHALL be able to edit the draft before copying. The system SHALL provide a "Copy to Clipboard" button. Draft generation SHALL complete within 15 seconds.

#### Scenario: Subject and body both rendered
- **WHEN** a draft is generated
- **THEN** both the subject line and email body are displayed in separate, editable fields

#### Scenario: User can edit draft inline
- **WHEN** a draft is displayed
- **THEN** the subject and body fields are editable text areas the user can modify freely

#### Scenario: Copy to clipboard works
- **WHEN** a user clicks "Copy to Clipboard"
- **THEN** the full email (subject + body) is copied to the system clipboard and a confirmation message "Copied!" is shown briefly

#### Scenario: Draft generation failure handled
- **WHEN** the OpenAI API returns an error during draft generation
- **THEN** the system displays "Draft generation failed. Please try again." and does not save a partial draft

---

### Requirement: Draft persistence
The system SHALL save each generated draft to the `cold_mail_drafts` table, linked to the HR contact and (optionally) to a job result. If a draft already exists for the same (user, hr_contact) pair, the new draft SHALL overwrite it.

#### Scenario: Draft saved to database
- **WHEN** a draft is successfully generated
- **THEN** it is saved to `cold_mail_drafts` with subject, body, generation timestamp, and optional job_result_id

#### Scenario: Existing draft overwritten on regenerate
- **WHEN** a user generates a new draft for an HR contact who already has a saved draft
- **THEN** the new draft replaces the old one in the database

## ADDED Requirements

### Requirement: Mark job as applied
The system SHALL allow a user to mark any job result as "Applied" via a button on the job card. Marking a job as applied SHALL be a permanent, irreversible action in v1. The job's `is_applied` flag and `applied_at` timestamp SHALL be persisted immediately in the `job_results` table.

#### Scenario: Applied button marks job correctly
- **WHEN** a user clicks the "Applied ✓" button on a job card
- **THEN** the job's `is_applied` field is set to true, `applied_at` is set to the current timestamp, and the card updates to show "Applied ✓" in a visually distinct style

#### Scenario: Applied state persists across sessions
- **WHEN** a user marks a job as applied and then closes and reopens the app
- **THEN** the job still shows as applied on the History page

#### Scenario: Applied button is not reversible in UI
- **WHEN** a job has been marked as applied
- **THEN** no "undo" or "remove applied" button is shown in v1

---

### Requirement: Applied jobs excluded from future searches
The system SHALL permanently exclude any job URL that has been marked as applied from appearing in future search results, regardless of when the new search is run. Exclusion SHALL be enforced at the API layer before scoring, not in the UI.

#### Scenario: Applied job URL does not reappear
- **WHEN** a user runs a new job search after marking a job as applied
- **THEN** the job with that URL does not appear in any fit tier of the new results

#### Scenario: Same role at different URL is not excluded
- **WHEN** a new job posting appears for the same title at the same company but with a different URL
- **THEN** the new posting is NOT excluded and appears in search results normally

---

### Requirement: Applied jobs history view
The system SHALL provide a History page listing all jobs the user has marked as applied, including the job title, company name, original job URL, fit tier at time of application, and the date it was applied. Jobs SHALL be listed in reverse chronological order.

#### Scenario: History page shows all applied jobs
- **WHEN** a user navigates to the History page
- **THEN** all jobs with `is_applied = true` are listed in reverse chronological order by `applied_at`

#### Scenario: Empty state for no applied jobs
- **WHEN** no jobs have been marked as applied yet
- **THEN** the History page displays "No applications tracked yet. Apply to jobs from the Job Search page."

#### Scenario: Job link accessible from history
- **WHEN** a user views an applied job in history
- **THEN** the original job URL is displayed and clickable, opening in a new tab

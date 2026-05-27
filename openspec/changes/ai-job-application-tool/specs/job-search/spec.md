## ADDED Requirements

### Requirement: Triggered job search
The system SHALL provide a "Search Jobs" button that triggers a live job search when clicked. A search SHALL only be executable when an active resume profile exists. The system SHALL display the timestamp of the last search run.

#### Scenario: Search triggered with active profile
- **WHEN** a user clicks "Search Jobs" and an active resume profile exists
- **THEN** the system begins fetching and scoring jobs, showing a progress indicator

#### Scenario: Search blocked without profile
- **WHEN** a user navigates to the Job Search page without an active resume profile
- **THEN** the "Search Jobs" button is disabled and a message prompts the user to upload a resume first

#### Scenario: Last search timestamp shown
- **WHEN** at least one previous search has been run
- **THEN** the Job Search page displays "Last searched: X hours/minutes ago" above the results

---

### Requirement: Job data retrieval from multiple sources
The system SHALL fetch job listings from JSearch (via RapidAPI) as the primary source and Remotive as the secondary source. All fetched jobs SHALL be filtered to postings from the last 48 hours only. The system SHALL fetch at least 50 candidate jobs before scoring to ensure enough depth for all three fit tiers.

#### Scenario: JSearch returns recent results
- **WHEN** a job search is triggered
- **THEN** the system queries JSearch with the user's target job titles and filters results to jobs posted within the last 48 hours

#### Scenario: Remotive supplements results
- **WHEN** a job search is triggered
- **THEN** the system also queries the Remotive API for remote jobs matching the profile, filtered to last 48 hours

#### Scenario: Applied jobs excluded from candidates
- **WHEN** jobs are fetched from APIs
- **THEN** any job whose URL exists in the `applied_jobs` table for the current user is excluded before scoring

#### Scenario: Fewer than 30 fresh results available
- **WHEN** combined sources return fewer than 30 qualifying jobs after deduplication and applied-job exclusion
- **THEN** the system returns all available results without forcing empty tiers, and displays "X jobs found — fewer than 30 available today"

---

### Requirement: AI fit scoring
The system SHALL score each candidate job using OpenAI GPT-4o-mini by comparing the structured resume profile against the job description. Each job SHALL receive a score from 0 to 100 and a one-line reason string. Scoring SHALL run concurrently for all candidate jobs to minimize total search time.

#### Scenario: Score and reason returned for each job
- **WHEN** a job description is sent to GPT-4o-mini with the resume profile
- **THEN** the response contains an integer score (0–100) and a non-empty reason string of 1 sentence

#### Scenario: Concurrent scoring completes within time limit
- **WHEN** 50 candidate jobs are scored concurrently
- **THEN** all scores are returned within 30 seconds

#### Scenario: Scoring API failure handled per job
- **WHEN** GPT-4o-mini returns an error for a specific job
- **THEN** that job is assigned a score of 0 and excluded from results; other jobs are unaffected

---

### Requirement: Fit tier bucketing
The system SHALL sort all scored jobs by score descending and assign the top 10 to the High Fit tier, positions 11–20 to the Medium Fit tier, and positions 21–30 to the Low Fit tier. Scores and reasons SHALL be stored alongside each job result.

#### Scenario: Exactly 10 jobs per tier
- **WHEN** 30 or more candidate jobs are scored
- **THEN** each fit tier contains exactly 10 jobs, ordered by score descending within the tier

#### Scenario: Tier labels displayed correctly
- **WHEN** job results are rendered
- **THEN** High Fit jobs display a green indicator, Medium Fit display yellow, and Low Fit display red

---

### Requirement: Job result display
The system SHALL display job results grouped by fit tier. Each job card SHALL show: job title, company name, location, salary range (if available), remote/hybrid/onsite label, posting date, fit score, fit reason, and a link to the original job posting. Results SHALL be cached in Redis for 2 hours to avoid redundant API calls.

#### Scenario: Job card renders all available fields
- **WHEN** a job result is displayed
- **THEN** the card shows title, company, location, posting date, fit score (0-100), and fit reason

#### Scenario: Original job link opens in new tab
- **WHEN** a user clicks the job link on a card
- **THEN** the actual job posting URL opens in a new browser tab

#### Scenario: Cached results served on re-render
- **WHEN** a user navigates away and returns to the Job Search page within 2 hours of the last search
- **THEN** the cached results are displayed instantly without triggering a new API call

#### Scenario: Find HR button available on each job card
- **WHEN** a job result is displayed
- **THEN** each card has a "Find HR →" button that navigates to the Cold Mail page pre-filled with that company's name and job context

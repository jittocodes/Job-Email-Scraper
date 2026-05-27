## ADDED Requirements

### Requirement: Company-based HR contact discovery
The system SHALL query the Apollo.io People Search API to find HR and recruiting contacts at a specified company. A minimum of 10 contacts SHALL be returned per company where available. The system SHALL search for contacts with titles matching: "HR", "Human Resources", "Recruiter", "Technical Recruiter", "Talent Acquisition", "Engineering Manager", or "Head of Engineering".

#### Scenario: Discovery triggered from job result
- **WHEN** a user clicks "Find HR →" on a job card
- **THEN** the Cold Mail page opens with the company name pre-filled and contact discovery runs automatically

#### Scenario: Discovery triggered manually
- **WHEN** a user types a company name into the company search field on the Cold Mail page and clicks "Find Contacts"
- **THEN** the system queries Apollo.io for HR/recruiting contacts at that company

#### Scenario: At least 10 contacts returned
- **WHEN** Apollo.io has sufficient data for the queried company
- **THEN** the system returns at least 10 contacts with name, title, and email

#### Scenario: Fewer than 10 contacts available
- **WHEN** Apollo.io returns fewer than 10 contacts for a company
- **THEN** all available contacts are shown with a note: "Only X contacts found for this company"

#### Scenario: Apollo API failure handled gracefully
- **WHEN** the Apollo.io API returns an error
- **THEN** the system displays "Contact discovery failed. Please try again." and does not cache partial results

---

### Requirement: Previously contacted people excluded from discovery
The system SHALL exclude any HR contact whose email appears in the `sent_mails` table (i.e., has been marked as sent) from contact discovery results. Exclusion SHALL happen before results are displayed, not after.

#### Scenario: Previously sent contact not shown
- **WHEN** Apollo returns a contact whose email is already in the `sent_mails` table for this user
- **THEN** that contact is filtered out of the displayed results silently

#### Scenario: Uncontacted people at same company still shown
- **WHEN** one person at Company X has been contacted previously
- **THEN** other uncontacted people at Company X still appear in discovery results

---

### Requirement: Apollo results cached
The system SHALL cache Apollo contact results in Redis for 24 hours per company name (case-insensitive). Within the cache TTL, contact discovery for a previously searched company SHALL return cached results without calling the Apollo API again. Cached contacts SHALL also be written to the `hr_contacts` table.

#### Scenario: Second search for same company uses cache
- **WHEN** a user searches for contacts at a company that was queried within the last 24 hours
- **THEN** results are served from cache/DB within 1 second, no Apollo API call is made

#### Scenario: Cache expiry triggers fresh lookup
- **WHEN** a user searches for contacts at a company whose cache entry is older than 24 hours
- **THEN** a fresh Apollo API call is made and the cache is refreshed

---

### Requirement: Contact card display
The system SHALL display each discovered HR contact as a card showing: full name, job title, email address, and a "Draft Email" button. Contacts that have been previously contacted (sent_mails) SHALL NOT appear. Contacts already in `hr_contacts` for this company SHALL be shown even if they came from cache.

#### Scenario: Contact card shows all fields
- **WHEN** a contact is displayed
- **THEN** the card shows the contact's full name, title, company, and email address

#### Scenario: Draft Email button present on each card
- **WHEN** contacts are displayed
- **THEN** each contact card has a "Draft Email" button that triggers cold email generation for that specific contact

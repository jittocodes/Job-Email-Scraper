## ADDED Requirements

### Requirement: Mark cold mail as sent
The system SHALL allow a user to mark a cold mail draft as "Sent" via a "Mark Sent ✓" button on the contact card. Marking as sent SHALL be a permanent action. The system SHALL record the contact's email, the draft used, and the timestamp in the `sent_mails` table.

#### Scenario: Mark Sent button available on contact card
- **WHEN** a contact card is displayed in the Cold Mail page
- **THEN** a "Mark Sent ✓" button is visible below the draft or on the card itself

#### Scenario: Marking sent records to database
- **WHEN** a user clicks "Mark Sent ✓" for a contact
- **THEN** a row is inserted into `sent_mails` with `hr_contact_id`, `cold_mail_draft_id`, `sent_at` timestamp, and `user_id`

#### Scenario: Card updates after marking sent
- **WHEN** a user marks a contact as sent
- **THEN** the contact card immediately updates to show "Sent ✓" in a visually distinct style and the "Mark Sent ✓" button is disabled

#### Scenario: Mark Sent is permanent in v1
- **WHEN** a contact has been marked as sent
- **THEN** no "undo" option is presented in the UI

---

### Requirement: Sent contacts excluded from future discovery
The system SHALL permanently exclude any HR contact whose email has been marked as sent from appearing in future contact discovery results for any company. Exclusion SHALL be enforced at the backend discovery layer before results are returned.

#### Scenario: Previously sent contact not returned by discovery
- **WHEN** a user runs contact discovery for a company where they have previously contacted someone
- **THEN** the previously contacted person's email does not appear in the new results

#### Scenario: Other contacts at same company still appear
- **WHEN** one contact at a company has been marked as sent
- **THEN** other uncontacted people at that company still appear in discovery results

#### Scenario: Exclusion persists across sessions
- **WHEN** a user closes and reopens the application
- **THEN** contacts previously marked as sent remain excluded from all future discovery results

---

### Requirement: Sent mails history view
The system SHALL display a Sent Mails section within the History page listing all contacts marked as sent. Each entry SHALL show: contact name, title, company, email, the subject line of the draft used, and the date sent. Entries SHALL be listed in reverse chronological order.

#### Scenario: History shows all sent contacts
- **WHEN** a user navigates to the History page
- **THEN** all contacts with a corresponding `sent_mails` entry are listed in reverse chronological order by `sent_at`

#### Scenario: Empty state for no sent mails
- **WHEN** no mails have been marked as sent yet
- **THEN** the Sent Mails section displays "No emails tracked yet. Draft and send emails from the Cold Mail page."

#### Scenario: Subject line shown in history
- **WHEN** a sent mail entry is displayed in History
- **THEN** the subject line from the associated `cold_mail_drafts` entry is shown alongside the contact's name and company

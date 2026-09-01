# User acceptance test plan

Use this plan in a production-like environment before the first launch and
after any release that changes permissions, ticket workflow, imports, assets,
notifications, or reporting. UAT supplements automated tests; it does not
replace the CI, security, backup, or load gates.

## Test record

| Field | Value |
| --- | --- |
| Release commit | |
| Environment and URL | |
| Test dates | |
| Business owner | |
| Test coordinator | |
| Database/data-set version | |
| CI run | |
| Security run | |
| Load-gate result | |

Do not put passwords, session cookies, reset tokens, or customer-confidential
attachments in this record. Store screenshots and exports in the company's
restricted release-evidence location.

## Entry criteria and test data

- The exact release commit has passed CI and Security.
- The environment uses PostgreSQL, HTTPS, production-like configuration, and
  non-production email recipients.
- A backup exists and the test environment can be reset.
- Create one active account for each role: Super Admin, Admin, Team Lead, and
  User. Create a second User assigned to the Team Lead and one User outside
  that team.
- Prepare a harmless PDF attachment, a disallowed executable test file, a
  unique asset serial number, and valid/invalid asset and user import files.
- Use synthetic names and content; do not copy unnecessary production personal
  data into UAT.

## Acceptance cases

Record Pass, Fail, or Blocked for every case and link evidence for failures.

| ID | Actor | Procedure | Expected result | Result/evidence |
| --- | --- | --- | --- | --- |
| UAT-01 | User | Sign in, sign out, then attempt to revisit a protected view. | Valid login succeeds; logout ends the session; protected data is unavailable afterward. | |
| UAT-02 | Imported User | Sign in using a temporary password. | The user must replace the password before accessing application data. | |
| UAT-03 | User | Create a categorized ticket and add a comment. | Ticket receives an ID, is visible to its requester, retains the comment, and enters the assignment workflow. | |
| UAT-04 | User | Attempt to view another user's ticket. | The ticket and its attachment are not disclosed. | |
| UAT-05 | Admin | Open the new ticket, assign it to an eligible support role, update it, and resolve it. | Every transition is retained, visible to authorized users, and reflected in history/audit data. | |
| UAT-06 | User | Reopen the resolved ticket with a reason within the permitted window. | Status becomes Reopened and the reason is retained. | |
| UAT-07 | Admin | Pause and resume a ticket's SLA timer. | Status/timer state changes correctly and the action is audited. | |
| UAT-08 | User/Admin | Upload the harmless PDF, download it as an authorized participant, then try the disallowed file. | Authorized PDF access works; unauthorized access and unsafe file upload are rejected. | |
| UAT-09 | Team Lead | View team members and team tickets, then try to view the out-of-team user's ticket. | Team data is available; out-of-scope user and ticket data are not disclosed. | |
| UAT-10 | Admin | Create and update a normal account, then attempt to manage a Super Admin. | Normal account management works; Super Admin access is protected. | |
| UAT-11 | Super Admin | Review all modules and manage a privileged account. | All configured administrative modules and privileged controls are available and audited. | |
| UAT-12 | Admin | Create an asset, reject a duplicate serial number, update it, and archive it. | Asset lifecycle works and duplicate identity is blocked. | |
| UAT-13 | Admin | Preview then commit valid asset and user imports; preview invalid/duplicate rows. | Valid rows commit atomically; invalid input reports errors without partial writes. | |
| UAT-14 | User/Admin | Search and open a knowledge article; Admin creates or updates one. | Users can read published knowledge; only authorized roles can manage it. | |
| UAT-15 | User | Request a password reset for existing and unknown usernames. | Both requests avoid account disclosure; the valid flow delivers a single-use, expiring reset. | |
| UAT-16 | Admin | Trigger a ticket event configured for email and run the outbox worker. | Expected message is delivered once; retry does not duplicate a sent message. | |
| UAT-17 | Admin | Review dashboards, notifications, ticket timestamps, and SLA deadlines in the configured timezone. | Counts match source records and dates/times are understandable and correct. | |
| UAT-18 | Auditor/Super Admin | Locate security-sensitive actions performed during UAT. | Actor, action, target, and time are present; earlier audit events cannot be edited through the product. | |
| UAT-19 | Coordinator | Run the authenticated smoke and load gates against this environment. | Both pass using the approved release thresholds, with results retained. | |
| UAT-20 | Operator | Restore the release backup to a separate database and verify login plus the UAT ticket history. | Restored records and attachments are consistent and usable. | |

## Defects and exit decision

Classify failures as Critical (security, data loss, or core service unavailable),
High (a primary workflow or role is unusable), Medium (workaround exists), or
Low (minor presentation issue). Link each failed case to a defect with owner,
target release, and retest evidence.

Launch requires all of the following:

- No open Critical or High defects.
- UAT-01 through UAT-20 pass; any accepted Medium or Low defect has written
  business-owner approval and a tracked remediation date.
- Automated CI, Security, smoke, load, and restore gates pass for the same
  release commit and environment.
- The business owner, service owner, security reviewer, and operations owner
  sign the decision below.

| Approval | Name | Decision | Date | Evidence/reference |
| --- | --- | --- | --- | --- |
| Business owner | | Approve / Reject | | |
| Service owner | | Approve / Reject | | |
| Security reviewer | | Approve / Reject | | |
| Operations owner | | Approve / Reject | | |

Any code or configuration change after approval invalidates the sign-off for
the changed release commit and requires proportionate retesting.

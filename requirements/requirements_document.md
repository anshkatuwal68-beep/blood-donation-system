# Requirements Document: Blood Donation System

Date: 2026-12-21 | Version 1.0 | Standard followed: ISO/IEC/IEEE 29148 style "shall" statements

## 1. Purpose and scope
The Blood Donation System helps a patient or relative find blood donors who are eligible today, post a blood request, follow its status and see blood stock. Donors register once. An administrator keeps requests and donor records correct.

**Out of scope for version 1:** donor login, SMS/email alerts, verified requesters, Nepali interface.

## 2. Stakeholders
See `stakeholder_analysis.md`.

## 3. Elicitation techniques
| Technique | How it was used | Result | Status |
|---|---|---|---|
| Brainstorming | Five project ideas were compared (blood donation, calorie tracker, expense tracker, library, student management) and blood donation was chosen for its social value and clear scope. | Project topic and scope | Used |
| Document analysis | Course lessons and the assignment brief were studied, and blood donation rules (eligible age, gap between donations, blood group compatibility) were collected from public guidelines and simplified for the project. | Eligibility and compatibility rules | Used |
| Prototyping | A working Flask prototype was built and shown step by step; feedback from each demo changed the screens and the validation rules. | Screens, validation messages | Used |
| User stories | Requirements were written as user stories with acceptance criteria and ranked with MoSCoW. | Product backlog | Used |
| Interviews / observation | Short interviews and observation of three classmates acting as donor, relative and administrator during user acceptance testing. | UAT results, usability fixes | Planned (Sprint 2) |

## 4. Functional requirements
| ID | Requirement | Story | Priority | Status |
|---|---|---|---|---|
| FR-01 | The system shall let a visitor register as a donor by entering name, gender, age, blood group, mobile number, city, optional email and optional last donation date. | US-01 | Must | Implemented |
| FR-02 | The system shall validate registrations: age between 18 and 60, a 10-digit Nepali mobile number starting with 97 or 98, a city, a valid blood group, a last donation date that is not in the future, and a phone number that is not already registered. | US-01 | Must | Implemented |
| FR-03 | The system shall let a visitor search donors by blood group and by city (partial, case-insensitive match). | US-02 | Must | Implemented |
| FR-04 | The system shall show for each result the name, blood group, city, phone number, last donation date and eligibility status. | US-02 | Must | Implemented |
| FR-05 | The system shall treat a donor as eligible only if aged 18 to 60 and at least 90 days have passed since the last donation. | US-03 | Must | Implemented |
| FR-06 | The system shall hide ineligible donors by default and, on request, show them with the reason and the date they can donate again. | US-03 | Must | Implemented |
| FR-07 | The system shall optionally include donors of compatible blood groups according to the compatibility table and list exact matches first. | US-04 | Should | Implemented |
| FR-08 | The system shall let a visitor submit a blood request with patient name, blood group, units required and blood bank. | US-05 | Must | Implemented |
| FR-09 | The system shall validate a request: name, valid blood group, 1 to 10 units and an existing blood bank. | US-05 | Must | Implemented |
| FR-10 | The system shall save a new request with status Pending and today's date, and then show the matching eligible donors. | US-05 | Must | Implemented |
| FR-11 | The system shall list requests newest first and filter them by status (Pending, Completed, Cancelled). | US-06 | Should | Implemented |
| FR-12 | The system shall show blood stock per blood bank and group with the status Low (under 8 units), Medium (8 to 15) or Sufficient (over 15). | US-07 | Should | Implemented |
| FR-13 | The system shall show dashboard statistics on the home page: registered donors, eligible donors, pending requests, units in stock and groups running low. | US-07 | Should | Implemented |
| FR-14 | The system shall protect the administration pages with a password and keep the administrator logged in with a session. | US-08 | Must | Implemented |
| FR-15 | The system shall let the administrator mark a request Completed or Cancelled. | US-08 | Must | Implemented |
| FR-16 | The system shall let the administrator delete a donor together with that donor's donation records. | US-08 | Must | Implemented |
| FR-17 | The system shall store donors, blood banks, stock, donations and requests permanently in a PostgreSQL database. | TS-01 | Must | Implemented |
| FR-18 | The system shall alert matching donors by SMS or email when a request is saved. | US-09 | Could | Planned |
| FR-19 | The system shall let donors log in and update their own details. | US-10 | Could | Planned |

## 5. Non-functional requirements
| ID | Category | Requirement | Measure | Status |
|---|---|---|---|---|
| NFR-01 | Performance | Pages shall load quickly for a normal amount of data. | Each page responds in under 2 seconds with up to 1,000 donors. | Met (measured locally) |
| NFR-02 | Usability | A first-time visitor shall complete registration or a search without training; error messages shall say what to fix; pages shall work on a phone screen. | UAT: 5 of 6 testers finish each task in under 2 minutes. | Partly met (UAT pending) |
| NFR-03 | Security | Administration shall be password-protected, SQL shall be parameterised and page output shall be escaped. | Admin pages redirect when logged out; SQL injection and script tags in input have no effect. | Partly met (no CSRF or HTTPS locally) |
| NFR-04 | Data integrity | The database shall refuse invalid data. | CHECK constraints on blood group and age, UNIQUE phone number, foreign keys between tables. | Met |
| NFR-05 | Reliability | Data shall survive a restart of the website. | All records are read from PostgreSQL, not kept in memory. | Met |
| NFR-06 | Compatibility | The website shall run on Windows and Linux and in current Chrome, Edge and Firefox. | Python 3.10 or newer, PostgreSQL 14 or newer. | Met |
| NFR-07 | Maintainability | Code shall be separated into pages, rules, data access and connection modules with a README. | A rule change (for example the 90-day gap) needs a change in one file only. | Met |
| NFR-08 | Privacy | Donor contact details shall not be freely visible to everyone. | Phone numbers shown only to verified requesters. | Not met (planned in TS-04) |
| NFR-09 | Scalability | The system shall keep working when the number of donors grows. | Filtering done in the database with pagination for over 10,000 donors. | Not met (future work) |

## 6. Constraints and assumptions
- Runs locally or on a free hosting plan with a free PostgreSQL database; free plans may sleep or expire.
- Donors enter true information; the system cannot verify phone numbers or donation dates.
- Eligibility and compatibility rules are simplified from WHO guidance (World Health Organization, 2012). The system does not replace medical screening.
- It is an academic prototype, not a certified medical system.

## 7. Traceability
Each requirement is linked to a user story above and to test cases in `../testing/test_cases.xlsx` (Traceability sheet).

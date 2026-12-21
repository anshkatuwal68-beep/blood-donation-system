"""Mermaid source text for the Gantt chart, class, sequence and activity diagrams."""

GANTT = """gantt
    title Blood Donation System - Project Schedule
    dateFormat YYYY-MM-DD
    axisFormat %d %b
    todayMarker off

    section Planning
    Choose topic and define scope             :done, pl1, 2026-12-02, 1d
    Create product backlog and priorities     :done, pl2, 2026-12-02, 2d

    section Sprint 1 - Build the prototype
    Database design and setup                 :done, a1, 2026-12-02, 4d
    Donor registration                        :done, a2, 2026-12-03, 5d
    Donor search and eligibility rules        :done, a3, 2026-12-04, 6d
    Blood requests and blood stock            :done, a4, 2026-12-07, 5d
    Admin panel                               :done, a5, 2026-12-09, 4d
    PostgreSQL data layer and bug fixes       :done, a6, 2026-12-09, 6d
    Testing and sprint review                 :done, a7, 2026-12-12, 5d
    Sprint 1 review                           :milestone, done, m1, 2026-12-16, 0d

    section Sprint 2 - Document, test, release
    Requirements and stakeholder analysis     :done, b1, 2026-12-19, 2d
    UML diagrams                              :done, b2, 2026-12-19, 3d
    Test design and execution                 :done, b3, 2026-12-19, 3d
    Trello board and GitHub repository        :b4, 2026-12-20, 4d
    Deployment on Render                      :active, b5, 2026-12-21, 6d
    User acceptance testing                   :b6, 2026-12-24, 5d
    Final report                              :active, b7, 2026-12-22, 9d
    Presentation and demo rehearsal           :b8, 2026-12-29, 5d
    Sprint 2 review and presentation          :milestone, crit, m2, 2027-01-03, 0d
"""

CLASS = """classDiagram
    direction LR
    class Donor {
        +int donor_id
        +String full_name
        +String gender
        +int age
        +String blood_group
        +String mobile_number
        +String address
        +Date last_donation_date
        +String email
    }
    class BloodBank {
        +int bloodbank_id
        +String bloodbank_name
        +String city
        +String contact_number
        +String manager_name
    }
    class BloodStock {
        +int stock_id
        +String blood_group
        +int available_units
        +status() String
    }
    class Donation {
        +int donation_id
        +Date donation_date
        +int units_donated
    }
    class BloodRequest {
        +int request_id
        +String patient_name
        +String blood_group
        +int units_required
        +Date request_date
        +String status
        +markCompleted()
        +cancel()
    }
    class Administrator {
        +login(password) bool
        +completeRequest(id)
        +cancelRequest(id)
        +deleteDonor(id)
    }
    class EligibilityRules {
        +int MIN_AGE = 18
        +int MAX_AGE = 60
        +int GAP_DAYS = 90
        +check(donor, today) bool
    }
    class MatchingService {
        +COMPATIBLE_DONORS
        +findDonors(group, city, includeCompatible, onlyEligible) List
    }

    Donor "1" --> "0..*" Donation : makes
    BloodBank "1" --> "0..*" Donation : receives
    BloodBank "1" --> "0..*" BloodStock : holds
    BloodBank "1" --> "0..*" BloodRequest : handles
    Administrator ..> BloodRequest : manages
    Administrator ..> Donor : deletes
    MatchingService ..> Donor : filters
    MatchingService ..> EligibilityRules : uses
"""

SEQ_REQUEST = """sequenceDiagram
    autonumber
    actor V as Visitor
    participant B as Browser
    participant A as Flask app<br/>(app.py)
    participant D as Data layer<br/>(data.py)
    participant L as Rules<br/>(logic.py)
    participant DB as PostgreSQL

    V->>B: Fill in the form and press Submit
    B->>A: POST /request (form data)
    A->>A: Validate the inputs
    alt inputs are invalid
        A-->>B: Show error messages
        B-->>V: Form with errors
    else inputs are valid
        A->>D: get_bank(bloodbank_id)
        D->>DB: SELECT blood bank by id
        DB-->>D: blood bank row
        D-->>A: blood bank
        A->>D: add_request(request with status Pending)
        D->>DB: INSERT request (Pending)
        DB-->>D: new request_id
        D-->>A: request saved
        A->>D: get_donors()
        D->>DB: SELECT all donors
        DB-->>D: donor rows
        D-->>A: donors
        A->>L: find_donors(donors, group, include_compatible)
        L-->>A: eligible matching donors
        A-->>B: Redirect to Find Donors page
        B-->>V: List of matching donors
    end
"""

SEQ_REGISTER = """sequenceDiagram
    autonumber
    actor V as Visitor
    participant A as Flask app<br/>(app.py)
    participant D as Data layer<br/>(data.py)
    participant DB as PostgreSQL

    V->>A: POST /register (form data)
    A->>A: Validate age, phone, date, group
    A->>D: phone_exists(phone)
    D->>DB: SELECT donor with this phone
    DB-->>D: matching rows
    D-->>A: true or false
    alt any validation error
        A-->>V: Show error messages and keep the form
    else all data valid
        A->>D: add_donor(donor)
        D->>DB: INSERT donor
        DB-->>D: donor_id
        D-->>A: donor saved
        A-->>V: Redirect with success message
    end
"""

ACTIVITY = """flowchart TB
    start(( )) --> v1

    subgraph VIS["Visitor (patient or relative)"]
        direction TB
        v1["Open the Request Blood page"] --> v2["Enter patient name, blood group, units and blood bank"]
        v2 --> v3["Press Submit"]
        v6["Contact a matching donor"]
    end

    subgraph SYS["System"]
        direction TB
        s1["Validate the inputs"] --> s2{"All inputs valid?"}
        s2 -- No --> s3["Show error messages"]
        s2 -- Yes --> s4["Save the request as Pending"]
        s4 --> s5["Find eligible donors<br/>including compatible groups"]
        s5 --> s6["Show the list of matching donors"]
    end

    subgraph ADM["Administrator"]
        direction TB
        a1["Log in and open the Admin panel"] --> a2["Review the pending request"]
        a2 --> a3{"Blood arranged?"}
        a3 -- Yes --> a4["Mark request Completed"]
        a3 -- No --> a5["Mark request Cancelled"]
    end

    v3 --> s1
    s3 --> v2
    s6 --> v6
    v6 --> a1
    a4 --> stop((( )))
    a5 --> stop

    style start fill:#111,stroke:#111
    style stop fill:#111,stroke:#111
"""

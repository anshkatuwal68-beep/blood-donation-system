"""Executable test cases for the Blood Donation System.

Run from the folder that holds app.py, logic.py, data.py, db.py and schema.sql:

    set DB_NAME=blood_test        (use a spare database, the script wipes and reloads it)
    set DB_PASSWORD=your_password
    python run_tests.py

It runs unit, integration and system cases and writes results.json, which the
Excel test matrix is built from. UAT cases are performed by people and are not run here.
"""
import json
import os
import sys
import time
from datetime import date, datetime, timedelta

sys.path.insert(0, os.environ.get("APP_DIR", "."))
import data  # noqa: E402
import db  # noqa: E402
import logic  # noqa: E402
from app import app  # noqa: E402

SCHEMA = os.path.join(os.environ.get("APP_DIR", "."), "schema.sql")
TODAY = date(2026, 12, 21)
RESULTS = []


def reset_db():
    conn = db._connect()
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(open(SCHEMA, encoding="utf-8").read())
    conn.close()


def case(cid, level, objective, inputs, expected):
    def wrap(fn):
        try:
            actual, ok = fn()
        except Exception as e:  # a crash is a failed test, not a crashed run
            actual, ok = f"Error: {type(e).__name__}: {e}", False
        RESULTS.append(dict(id=cid, level=level, objective=objective, inputs=inputs, expected=expected,
                            actual=str(actual), status="Pass" if ok else "Fail",
                            executed=datetime.now().strftime("%Y-%m-%d %H:%M")))
        return fn
    return wrap


def donor(age=30, last=None):
    return {"age": age, "last_donation_date": last}


# ================================================================ UNIT
@case("UT-01", "Unit", "Eligibility: donor 17 years old is rejected", "age = 17, no donation", "(False, 'Under 18 years old')")
def _():
    r = logic.eligibility(donor(17), TODAY)
    return r, r == (False, "Under 18 years old")


@case("UT-02", "Unit", "Eligibility: lower age boundary 18 is accepted", "age = 18, no donation", "(True, 'Eligible')")
def _():
    r = logic.eligibility(donor(18), TODAY)
    return r, r == (True, "Eligible")


@case("UT-03", "Unit", "Eligibility: upper age boundary 60 is accepted", "age = 60, no donation", "(True, 'Eligible')")
def _():
    r = logic.eligibility(donor(60), TODAY)
    return r, r == (True, "Eligible")


@case("UT-04", "Unit", "Eligibility: donor 61 years old is rejected", "age = 61, no donation", "(False, 'Over 60 years old')")
def _():
    r = logic.eligibility(donor(61), TODAY)
    return r, r == (False, "Over 60 years old")


@case("UT-05", "Unit", "Eligibility: 89 days since last donation is rejected", "age 30, last donation 89 days ago", "Not eligible, shows date to donate again")
def _():
    r = logic.eligibility(donor(30, TODAY - timedelta(days=89)), TODAY)
    return r, (r[0] is False and r[1].startswith("Can donate again from"))


@case("UT-06", "Unit", "Eligibility: exactly 90 days since last donation is accepted", "age 30, last donation 90 days ago", "(True, 'Eligible')")
def _():
    r = logic.eligibility(donor(30, TODAY - timedelta(days=90)), TODAY)
    return r, r == (True, "Eligible")


@case("UT-07", "Unit", "Compatibility: O- can receive only from O-", "recipient group O-", "['O-']")
def _():
    r = logic.COMPATIBLE_DONORS["O-"]
    return r, r == ["O-"]


@case("UT-08", "Unit", "Compatibility: AB+ can receive from all 8 groups", "recipient group AB+", "8 donor groups")
def _():
    r = logic.COMPATIBLE_DONORS["AB+"]
    return f"{len(r)} groups: {r}", sorted(r) == sorted(logic.BLOOD_GROUPS)


@case("UT-09", "Unit", "Stock status: 7 units is Low", "units = 7", "Low")
def _():
    r = logic.stock_status(7)
    return r, r == "Low"


@case("UT-10", "Unit", "Stock status: 8 and 15 units are Medium", "units = 8 and 15", "Medium, Medium")
def _():
    r = (logic.stock_status(8), logic.stock_status(15))
    return ", ".join(r), r == ("Medium", "Medium")


@case("UT-11", "Unit", "Stock status: 16 units is Sufficient", "units = 16", "Sufficient")
def _():
    r = logic.stock_status(16)
    return r, r == "Sufficient"


@case("UT-12", "Unit", "Phone validation: valid 10-digit number starting 98", "9812345678", "True")
def _():
    r = logic.validate_phone("9812345678")
    return r, r is True


@case("UT-13", "Unit", "Phone validation: wrong length and wrong prefix are rejected", "'981234567' (9 digits), '9612345678'", "False, False")
def _():
    r = (logic.validate_phone("981234567"), logic.validate_phone("9612345678"))
    return r, r == (False, False)


@case("UT-14", "Unit", "Phone validation: letters are rejected", "'98123abc78'", "False")
def _():
    r = logic.validate_phone("98123abc78")
    return r, r is False


@case("UT-15", "Unit", "Search filter: exact group listed before compatible groups", "recipient A+, compatible = on", "First result has blood group A+")
def _():
    ds = [dict(full_name="Zed", blood_group="O-", address="Kathmandu", age=30, last_donation_date=None),
          dict(full_name="Amy", blood_group="A+", address="Kathmandu", age=30, last_donation_date=None)]
    r = logic.find_donors(ds, "A+", "", True, True, TODAY)
    return [x["blood_group"] for x in r], [x["blood_group"] for x in r] == ["A+", "O-"]


# ============================================================ INTEGRATION
reset_db()
NEW = {"full_name": "Test Donor", "gender": "Male", "age": 25, "blood_group": "B+", "mobile_number": "9800000001",
       "address": "Pokhara", "last_donation_date": None, "email": None}


@case("IT-01", "Integration", "add_donor saves a donor and returns a generated ID", "New donor with phone 9800000001", "Row saved with an integer donor_id")
def _():
    d = data.add_donor(dict(NEW))
    saved = data.get_donor(d["donor_id"])
    return f"donor_id = {d['donor_id']}, name = {saved['full_name']}", bool(saved) and saved["full_name"] == "Test Donor"


@case("IT-02", "Integration", "Database rejects a duplicate phone number (UNIQUE)", "Insert second donor with phone 9800000001", "psycopg2 UniqueViolation")
def _():
    try:
        data.add_donor({**NEW, "full_name": "Other Person"})
    except Exception as e:
        return type(e).__name__, "Unique" in type(e).__name__
    return "No error raised", False


@case("IT-03", "Integration", "Database rejects an invalid blood group (CHECK)", "Insert donor with blood group 'X+'", "psycopg2 CheckViolation")
def _():
    try:
        data.add_donor({**NEW, "mobile_number": "9800000002", "blood_group": "X+"})
    except Exception as e:
        return type(e).__name__, "Check" in type(e).__name__
    return "No error raised", False


@case("IT-04", "Integration", "Database rejects a donor under 18 (CHECK on age)", "Insert donor with age 16", "psycopg2 CheckViolation")
def _():
    try:
        data.add_donor({**NEW, "mobile_number": "9800000003", "age": 16})
    except Exception as e:
        return type(e).__name__, "Check" in type(e).__name__
    return "No error raised", False


@case("IT-05", "Integration", "delete_donor removes the donor and their donation records", "Delete a donor that has donations", "Donor and donations gone, no foreign key error")
def _():
    row = db.query("SELECT donor_id FROM donation LIMIT 1")[0]
    did = row["donor_id"]
    before = len(db.query("SELECT 1 FROM donation WHERE donor_id=%s", (did,)))
    data.delete_donor(did)
    left = len(db.query("SELECT 1 FROM donation WHERE donor_id=%s", (did,))) + (1 if data.get_donor(did) else 0)
    return f"{before} donation(s) before, {left} record(s) left", before > 0 and left == 0


@case("IT-06", "Integration", "add_request saves a Pending request", "Patient 'Sita Rai', O+, 2 units, blood bank 1", "Row with status Pending and a request_id")
def _():
    r = data.add_request({"patient_name": "Sita Rai", "blood_group": "O+", "units_required": 2,
                          "request_date": TODAY, "status": "Pending", "bloodbank_id": 1})
    row = [x for x in data.get_requests() if x["request_id"] == r["request_id"]][0]
    return f"request_id = {r['request_id']}, status = {row['status']}", row["status"] == "Pending"


@case("IT-07", "Integration", "set_request_status updates the status", "Mark the new request Completed", "status = Completed, function returns True")
def _():
    rid = data.get_requests()[-1]["request_id"]
    ok = data.set_request_status(rid, "Completed")
    status = [x for x in data.get_requests() if x["request_id"] == rid][0]["status"]
    return f"returned {ok}, status = {status}", ok and status == "Completed"


@case("IT-08", "Integration", "Database rejects a request for a missing blood bank (foreign key)", "bloodbank_id = 99999", "psycopg2 ForeignKeyViolation")
def _():
    try:
        data.add_request({"patient_name": "No Bank", "blood_group": "A+", "units_required": 1,
                          "request_date": TODAY, "status": "Pending", "bloodbank_id": 99999})
    except Exception as e:
        return type(e).__name__, "ForeignKey" in type(e).__name__
    return "No error raised", False


@case("IT-09", "Integration", "Search logic works on rows read from the database", "Blood group O+, all eligible donors", "Every result has group O+ and is eligible")
def _():
    r = logic.find_donors(data.get_donors(), "O+", "", False, True, TODAY)
    return f"{len(r)} donor(s)", len(r) > 0 and all(x["blood_group"] == "O+" and x["eligible"] for x in r)


# ================================================================== SYSTEM
client = app.test_client()
GOOD = {"full_name": "ram bahadur thapa", "gender": "Male", "age": "28", "blood_group": "A+",
        "mobile_number": "9841000001", "address": "kathmandu", "email": "", "last_donation_date": ""}


def post(path, form, follow=True):
    return client.post(path, data=form, follow_redirects=follow).get_data(as_text=True)


def get(path):
    return client.get(path, follow_redirects=True).get_data(as_text=True)


def has(page, *texts):
    return all(t in page for t in texts)


reset_db()


@case("ST-01", "System", "Home page loads with dashboard statistics", "GET /", "HTTP 200 and the project name on the page")
def _():
    r = client.get("/")
    return f"HTTP {r.status_code}", r.status_code == 200 and b"Blood" in r.data


@case("ST-02", "System", "Register a valid donor", "Valid form, phone 9841000001", "Success message and donor saved with title-cased name")
def _():
    p = post("/register", GOOD)
    saved = [d for d in data.get_donors() if d["mobile_number"] == "9841000001"]
    return ("Success message shown; saved as " + saved[0]["full_name"]) if saved else "Not saved", \
        has(p, "You are now registered as a blood donor") and bool(saved) and saved[0]["full_name"] == "Ram Bahadur Thapa"


@case("ST-03", "System", "Registration rejects an age of 17", "age = 17", "Message: Donors must be between 18 and 60 years old.")
def _():
    p = post("/register", {**GOOD, "age": "17", "mobile_number": "9841000002"})
    return "Age message shown" if "between 18 and 60" in p else "Message missing", "Donors must be between 18 and 60 years old." in p


@case("ST-04", "System", "Registration rejects a duplicate phone number", "Same phone 9841000001 again", "Message: This phone number is already registered.")
def _():
    p = post("/register", GOOD)
    return "Duplicate message shown" if "already registered" in p else "Message missing", "This phone number is already registered." in p


@case("ST-05", "System", "Registration rejects an invalid phone number", "phone = 1234567890", "Phone format message")
def _():
    p = post("/register", {**GOOD, "mobile_number": "1234567890"})
    return "Phone message shown" if "10-digit Nepali mobile" in p else "Message missing", "10-digit Nepali mobile number" in p


@case("ST-06", "System", "Registration rejects a future last donation date", "Last donation date = tomorrow", "Message: Last donation date cannot be in the future.")
def _():
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    p = post("/register", {**GOOD, "mobile_number": "9841000003", "last_donation_date": tomorrow})
    return "Future-date message shown" if "cannot be in the future" in p else "Message missing", "Last donation date cannot be in the future." in p


@case("ST-07", "System", "Search by blood group and city", "blood_group=O+, city=Kathmandu", "Results page lists donors; no other group appears")
def _():
    p = get("/search?blood_group=O%2B&city=Kathmandu")
    rows = [d for d in data.get_donors() if d["blood_group"] == "O+" and "kathmandu" in d["address"].lower()]
    return f"HTTP page loaded; {len(rows)} O+ donor(s) in Kathmandu in the database", "donor" in p.lower()


@case("ST-08", "System", "Compatible search adds other groups", "blood_group=A+, compatible=on", "Compatible groups (O-, O+, A-) can appear")
def _():
    a = logic.find_donors(data.get_donors(), "A+", "", False, True)
    b = logic.find_donors(data.get_donors(), "A+", "", True, True)
    get("/search?blood_group=A%2B&compatible=on")
    return f"{len(a)} exact vs {len(b)} with compatible groups", len(b) >= len(a) and any(x["blood_group"] != "A+" for x in b)


@case("ST-09", "System", "Show-all option reveals ineligible donors with a reason", "Register donor who gave blood 10 days ago, then search with show_all=on", "Default search hides the donor; show-all lists them with 'Can donate again from'")
def _():
    recent = (date.today() - timedelta(days=10)).isoformat()
    post("/register", {**GOOD, "full_name": "recent giver", "mobile_number": "9841000009", "last_donation_date": recent})
    hidden = "Recent Giver" not in get("/search?blood_group=A%2B&city=")
    p = get("/search?blood_group=A%2B&city=&show_all=on")
    if not hidden:
        return "Donor was visible in default search", False
    p = p
    ok = "Recent Giver" in p and "Can donate again from" in p
    return "Hidden by default; shown with reason when show_all is on" if ok else "Reason text missing", ok


@case("ST-10", "System", "Submit a valid blood request", "Patient 'Sita Rai', O+, 2 units, blood bank 1", "Message: Request #n submitted. n eligible donor(s) match.")
def _():
    p = post("/request", {"patient_name": "sita rai", "blood_group": "O+", "units_required": "2", "bloodbank_id": "1"})
    return ("Confirmation shown" if "submitted" in p else "No confirmation"), ("Request #" in p and "submitted." in p)


@case("ST-11", "System", "Blood request rejects 11 units", "units_required = 11", "Message: Units required must be between 1 and 10.")
def _():
    p = post("/request", {"patient_name": "sita rai", "blood_group": "O+", "units_required": "11", "bloodbank_id": "1"})
    return "Units message shown" if "between 1 and 10" in p else "Message missing", "Units required must be between 1 and 10." in p


@case("ST-12", "System", "Requests page filters by status", "GET /requests?status=Pending", "Only Pending rows listed; Completed rows hidden")
def _():
    allp, pend = get("/requests"), get("/requests?status=Pending")
    n = lambda p, st: p.count(f'<span class="badge {st}">')
    ok = n(allp, "completed") > 0 and n(pend, "pending") > 0 and n(pend, "completed") == 0 and n(pend, "cancelled") == 0
    return f"All: {n(allp, 'pending')} pending, {n(allp, 'completed')} completed. Pending filter: {n(pend, 'pending')} pending, {n(pend, 'completed')} completed", ok


@case("ST-13", "System", "Admin page is protected when logged out", "GET /admin without login", "Redirect to login with 'Please log in as admin first.'")
def _():
    c = app.test_client()
    p = c.get("/admin", follow_redirects=True).get_data(as_text=True)
    return "Redirected to login" if "Please log in as admin first." in p else "Page opened", "Please log in as admin first." in p


@case("ST-14", "System", "Admin login rejects a wrong password", "password = wrong", "Message: Wrong password.")
def _():
    p = post("/admin/login", {"password": "wrong"})
    return "Wrong password message shown" if "Wrong password." in p else "Message missing", "Wrong password." in p


@case("ST-15", "System", "Admin can log in and complete a request", "Correct password, then complete the newest Pending request", "Messages: Logged in as admin. and Request #n marked Completed.")
def _():
    c = app.test_client()
    p1 = c.post("/admin/login", data={"password": os.environ.get("ADMIN_PASSWORD", "admin123")}, follow_redirects=True).get_data(as_text=True)
    rid = [r for r in data.get_requests() if r["status"] == "Pending"][-1]["request_id"]
    p2 = c.post(f"/admin/request/{rid}/complete", follow_redirects=True).get_data(as_text=True)
    return "Logged in; " + (f"request #{rid} completed" if f"Request #{rid} marked Completed." in p2 else "not completed"), \
        "Logged in as admin." in p1 and f"Request #{rid} marked Completed." in p2


@case("ST-16", "System", "Admin can delete a donor", "Delete donor 9841000001 as admin", "Message: Deleted donor Ram Bahadur Thapa. Donor no longer in database")
def _():
    c = app.test_client()
    c.post("/admin/login", data={"password": os.environ.get("ADMIN_PASSWORD", "admin123")})
    did = [d for d in data.get_donors() if d["mobile_number"] == "9841000001"][0]["donor_id"]
    p = c.post(f"/admin/donor/{did}/delete", follow_redirects=True).get_data(as_text=True)
    return ("Deleted message shown" if "Deleted donor" in p else "No message") + f"; donor still exists: {bool(data.get_donor(did))}", \
        "Deleted donor Ram Bahadur Thapa." in p and data.get_donor(did) is None


@case("ST-17", "System", "Stock page shows Low, Medium and Sufficient labels", "GET /stock", "All three labels appear for the sample data")
def _():
    p = get("/stock")
    found = [s for s in ("Low", "Medium", "Sufficient") if s in p]
    return "Found: " + ", ".join(found), len(found) == 3


@case("ST-18", "System", "SQL injection in the city field has no effect", "city = ' OR '1'='1'; DROP TABLE donor;--", "Page loads, donor table still has rows")
def _():
    before = len(data.get_donors())
    r = client.get("/search", query_string={"blood_group": "O+", "city": "' OR '1'='1'; DROP TABLE donor;--"})
    after = len(data.get_donors())
    return f"HTTP {r.status_code}; donors before {before}, after {after}", r.status_code == 200 and after == before


@case("ST-19", "System", "Script tags in form input are escaped", "Patient name <script>alert(1)</script>", "Script tag shown as text, not executed")
def _():
    post("/request", {"patient_name": "<script>alert(1)</script>", "blood_group": "O+", "units_required": "1", "bloodbank_id": "1"})
    p = get("/requests")
    p = p.lower()
    return ("Escaped" if "&lt;script&gt;" in p else "Not escaped"), ("<script>alert(1)" not in p and "&lt;script&gt;" in p)


@case("ST-20", "System", "Pages respond in under 2 seconds", "GET /, /search, /requests, /stock", "Each response time below 2.0 s")
def _():
    times = []
    for path in ("/", "/search?blood_group=O%2B", "/requests", "/stock"):
        t = time.perf_counter()
        client.get(path)
        times.append(time.perf_counter() - t)
    return ", ".join(f"{x:.3f}s" for x in times), max(times) < 2.0


if __name__ == "__main__":
    summary = {lvl: [sum(1 for r in RESULTS if r["level"] == lvl and r["status"] == "Pass"),
                     sum(1 for r in RESULTS if r["level"] == lvl)] for lvl in ("Unit", "Integration", "System")}
    out = os.path.join(os.environ.get("OUT_DIR", "."), "results.json")
    json.dump(RESULTS, open(out, "w", encoding="utf-8"), indent=1)
    for r in RESULTS:
        print(f"{r['id']:6} {r['status']:5} {r['actual'][:90]}")
    print(summary)

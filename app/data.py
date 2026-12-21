"""Data access functions backed by PostgreSQL.

Every function the website needs lives here. The pages in app.py call
these functions and never write SQL themselves.
"""
import db


# ----------------------------------------------------------------- donors
def get_donors():
    return db.query("SELECT * FROM donor ORDER BY donor_id")


def get_donor(donor_id):
    rows = db.query("SELECT * FROM donor WHERE donor_id = %s", (donor_id,))
    return rows[0] if rows else None


def add_donor(donor):
    row = db.execute(
        """
        INSERT INTO donor (full_name, gender, age, blood_group, mobile_number,
                           address, last_donation_date, email)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING donor_id
        """,
        (donor["full_name"], donor["gender"], donor["age"], donor["blood_group"],
         donor["mobile_number"], donor["address"], donor["last_donation_date"],
         donor.get("email") or None),
        returning=True,
    )
    donor["donor_id"] = row["donor_id"]
    return donor


def delete_donor(donor_id):
    # Donations reference the donor, so remove those first.
    db.execute("DELETE FROM donation WHERE donor_id = %s", (donor_id,))
    db.execute("DELETE FROM donor WHERE donor_id = %s", (donor_id,))


def phone_exists(phone):
    rows = db.query("SELECT 1 FROM donor WHERE mobile_number = %s", (phone,))
    return bool(rows)


# ------------------------------------------------------------- blood banks
def get_banks():
    return db.query("SELECT * FROM bloodbank ORDER BY bloodbank_id")


def get_bank(bank_id):
    rows = db.query("SELECT * FROM bloodbank WHERE bloodbank_id = %s", (bank_id,))
    return rows[0] if rows else None


def get_stock():
    return db.query("SELECT * FROM bloodstock ORDER BY stock_id")


# ---------------------------------------------------------------- requests
def get_requests():
    return db.query("SELECT * FROM bloodrequest ORDER BY request_id")


def add_request(req):
    row = db.execute(
        """
        INSERT INTO bloodrequest (patient_name, blood_group, units_required,
                                  request_date, status, bloodbank_id)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING request_id
        """,
        (req["patient_name"], req["blood_group"], req["units_required"],
         req["request_date"], req["status"], req["bloodbank_id"]),
        returning=True,
    )
    req["request_id"] = row["request_id"]
    return req


def set_request_status(request_id, status):
    return db.execute(
        "UPDATE bloodrequest SET status = %s WHERE request_id = %s",
        (status, request_id),
    ) > 0

"""Business rules: donor eligibility, blood compatibility and stock status."""
from datetime import date, timedelta

BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]

MIN_AGE = 18
MAX_AGE = 60
GAP_DAYS = 90  # about 3 months between donations

# recipient group -> donor groups that can give to them
COMPATIBLE_DONORS = {
    "O-": ["O-"],
    "O+": ["O+", "O-"],
    "A-": ["A-", "O-"],
    "A+": ["A+", "A-", "O+", "O-"],
    "B-": ["B-", "O-"],
    "B+": ["B+", "B-", "O+", "O-"],
    "AB-": ["AB-", "A-", "B-", "O-"],
    "AB+": ["AB+", "AB-", "A+", "A-", "B+", "B-", "O+", "O-"],
}


def eligibility(donor, today=None):
    """Return (is_eligible, reason). reason explains why not, or is 'Eligible'."""
    today = today or date.today()
    if donor["age"] < MIN_AGE:
        return False, f"Under {MIN_AGE} years old"
    if donor["age"] > MAX_AGE:
        return False, f"Over {MAX_AGE} years old"
    last = donor.get("last_donation_date")
    if last:
        next_date = last + timedelta(days=GAP_DAYS)
        if today < next_date:
            return False, f"Can donate again from {next_date.strftime('%d %b %Y')}"
    return True, "Eligible"


def find_donors(donors, blood_group="", city="", include_compatible=False, only_eligible=True, today=None):
    """Filter donors for the search page. Returns a list of dicts with eligibility info."""
    groups = None
    if blood_group:
        groups = COMPATIBLE_DONORS[blood_group] if include_compatible else [blood_group]

    results = []
    for d in donors:
        if groups is not None and d["blood_group"] not in groups:
            continue
        if city and city.lower() not in d["address"].lower():
            continue
        ok, reason = eligibility(d, today)
        if only_eligible and not ok:
            continue
        results.append({**d, "eligible": ok, "reason": reason})

    # exact blood group matches first, then by name
    results.sort(key=lambda r: (r["blood_group"] != blood_group, r["full_name"]))
    return results


def stock_status(units):
    if units < 8:
        return "Low"
    if units <= 15:
        return "Medium"
    return "Sufficient"


def total_stock_by_group(stock):
    totals = {g: 0 for g in BLOOD_GROUPS}
    for s in stock:
        totals[s["blood_group"]] += s["available_units"]
    return totals


def validate_phone(phone):
    """Nepali mobile numbers: 10 digits starting with 97 or 98."""
    return len(phone) == 10 and phone.isdigit() and phone[:2] in ("97", "98")

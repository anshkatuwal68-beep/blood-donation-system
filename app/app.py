import os
from datetime import date
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for

import data
import logic

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-me")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")


def admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Please log in as admin first.", "error")
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapper


@app.context_processor
def inject_globals():
    return {"blood_groups": logic.BLOOD_GROUPS, "is_admin": session.get("is_admin", False)}


# ---------------------------------------------------------------- public pages
@app.route("/")
def index():
    donors = data.get_donors()
    eligible = [d for d in donors if logic.eligibility(d)[0]]
    pending = [r for r in data.get_requests() if r["status"] == "Pending"]
    totals = logic.total_stock_by_group(data.get_stock())
    stats = {
        "donors": len(donors),
        "eligible": len(eligible),
        "pending": len(pending),
        "units": sum(totals.values()),
    }
    low_groups = [g for g, u in totals.items() if u < 15]
    return render_template("index.html", stats=stats, totals=totals, low_groups=low_groups,
                           status_of=logic.stock_status)


@app.route("/register", methods=["GET", "POST"])
def register():
    form = {}
    if request.method == "POST":
        form = {k: request.form.get(k, "").strip() for k in
                ("full_name", "gender", "age", "blood_group", "mobile_number", "address", "email", "last_donation_date")}
        errors = []

        if len(form["full_name"]) < 3:
            errors.append("Please enter your full name.")
        if form["gender"] not in ("Male", "Female", "Other"):
            errors.append("Please select a gender.")
        try:
            age = int(form["age"])
            if age < logic.MIN_AGE or age > logic.MAX_AGE:
                errors.append(f"Donors must be between {logic.MIN_AGE} and {logic.MAX_AGE} years old.")
        except ValueError:
            age = 0
            errors.append("Age must be a number.")
        if form["blood_group"] not in logic.BLOOD_GROUPS:
            errors.append("Please select a valid blood group.")
        if not logic.validate_phone(form["mobile_number"]):
            errors.append("Phone must be a 10-digit Nepali mobile number starting with 97 or 98.")
        elif data.phone_exists(form["mobile_number"]):
            errors.append("This phone number is already registered.")
        if len(form["address"]) < 2:
            errors.append("Please enter your city.")
        if form["email"] and ("@" not in form["email"] or "." not in form["email"]):
            errors.append("Email looks invalid.")

        last_date = None
        if form["last_donation_date"]:
            try:
                last_date = date.fromisoformat(form["last_donation_date"])
                if last_date > date.today():
                    errors.append("Last donation date cannot be in the future.")
            except ValueError:
                errors.append("Last donation date is invalid.")

        if errors:
            for e in errors:
                flash(e, "error")
        else:
            data.add_donor({
                "full_name": form["full_name"].title(), "gender": form["gender"], "age": age,
                "blood_group": form["blood_group"], "mobile_number": form["mobile_number"],
                "address": form["address"].title(), "last_donation_date": last_date,
                "email": form["email"],
            })
            flash("Thank you! You are now registered as a blood donor.", "success")
            return redirect(url_for("search"))
    return render_template("register.html", form=form, today=date.today().isoformat())


@app.route("/search")
def search():
    bg = request.args.get("blood_group", "")
    city = request.args.get("city", "").strip()
    compatible = request.args.get("compatible") == "on"
    show_all = request.args.get("show_all") == "on"
    searched = "blood_group" in request.args or "city" in request.args

    if bg not in logic.BLOOD_GROUPS:
        bg = ""
    results = []
    if searched:
        results = logic.find_donors(data.get_donors(), bg, city, compatible, only_eligible=not show_all)
    return render_template("search.html", results=results, bg=bg, city=city, compatible=compatible,
                           show_all=show_all, searched=searched, compat_map=logic.COMPATIBLE_DONORS)


@app.route("/request", methods=["GET", "POST"])
def blood_request():
    form = {}
    if request.method == "POST":
        form = {k: request.form.get(k, "").strip() for k in ("patient_name", "blood_group", "units_required", "bloodbank_id")}
        errors = []
        if len(form["patient_name"]) < 3:
            errors.append("Please enter the patient's name.")
        if form["blood_group"] not in logic.BLOOD_GROUPS:
            errors.append("Please select a blood group.")
        try:
            units = int(form["units_required"])
            if not 1 <= units <= 10:
                errors.append("Units required must be between 1 and 10.")
        except ValueError:
            units = 0
            errors.append("Units required must be a number.")
        bank = None
        try:
            bank = data.get_bank(int(form["bloodbank_id"]))
        except ValueError:
            pass
        if not bank:
            errors.append("Please select a blood bank.")

        if errors:
            for e in errors:
                flash(e, "error")
        else:
            req = data.add_request({
                "patient_name": form["patient_name"].title(), "blood_group": form["blood_group"],
                "units_required": units, "request_date": date.today(), "status": "Pending",
                "bloodbank_id": bank["bloodbank_id"],
            })
            matches = logic.find_donors(data.get_donors(), form["blood_group"], "", include_compatible=True)
            flash(f"Request #{req['request_id']} submitted. {len(matches)} eligible donor(s) match this blood group.", "success")
            return redirect(url_for("search", blood_group=form["blood_group"], compatible="on", city=""))
    return render_template("request.html", form=form, banks=data.get_banks())


@app.route("/requests")
def requests_list():
    status = request.args.get("status", "")
    rows = data.get_requests()
    if status in ("Pending", "Completed", "Cancelled"):
        rows = [r for r in rows if r["status"] == status]
    rows = sorted(rows, key=lambda r: r["request_id"], reverse=True)
    banks = {b["bloodbank_id"]: b for b in data.get_banks()}
    return render_template("requests.html", rows=rows, banks=banks, status=status)


@app.route("/stock")
def stock():
    banks = {b["bloodbank_id"]: b for b in data.get_banks()}
    rows = [{**s, "bank": banks[s["bloodbank_id"]], "status": logic.stock_status(s["available_units"])}
            for s in data.get_stock()]
    rows.sort(key=lambda r: (r["bank"]["bloodbank_name"], r["blood_group"]))
    return render_template("stock.html", rows=rows)


# ----------------------------------------------------------------------- admin
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["is_admin"] = True
            flash("Logged in as admin.", "success")
            return redirect(url_for("admin"))
        flash("Wrong password.", "error")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    flash("Logged out.", "success")
    return redirect(url_for("index"))


@app.route("/admin")
@admin_required
def admin():
    donors = sorted(data.get_donors(), key=lambda d: d["donor_id"])
    donors = [{**d, "eligible": logic.eligibility(d)[0]} for d in donors]
    reqs = sorted(data.get_requests(), key=lambda r: r["request_id"], reverse=True)
    banks = {b["bloodbank_id"]: b for b in data.get_banks()}
    return render_template("admin.html", donors=donors, reqs=reqs, banks=banks)


@app.route("/admin/donor/<int:donor_id>/delete", methods=["POST"])
@admin_required
def delete_donor(donor_id):
    donor = data.get_donor(donor_id)
    if donor:
        data.delete_donor(donor_id)
        flash(f"Deleted donor {donor['full_name']}.", "success")
    return redirect(url_for("admin"))


@app.route("/admin/request/<int:request_id>/<action>", methods=["POST"])
@admin_required
def update_request(request_id, action):
    status = {"complete": "Completed", "cancel": "Cancelled"}.get(action)
    if status and data.set_request_status(request_id, status):
        flash(f"Request #{request_id} marked {status}.", "success")
    return redirect(url_for("admin"))


if __name__ == "__main__":
    app.run(debug=True)

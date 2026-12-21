# Blood Donation System

A Flask web app for registering blood donors, finding eligible donors, posting blood requests and tracking blood stock.

## Run it

```bash
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000

Admin password (change it before showing anyone else): `admin123`
Set your own with the `ADMIN_PASSWORD` environment variable.

## Features

- Donor registration with validation (age 18-60, Nepali mobile number, no duplicate phones)
- Donor search by blood group and city
- Eligibility rule: at least 90 days since the last donation
- Blood compatibility (for example O- can donate to every group)
- Blood requests with matching donors shown after submitting
- Blood stock page with Low / Medium / Sufficient status
- Admin panel to complete or cancel requests and delete donors

## Files

| File | Purpose |
|------|---------|
| `app.py` | Routes and form validation |
| `logic.py` | Eligibility, compatibility and stock rules |
| `data.py` | Data access (temporary in-memory data; PostgreSQL comes next) |
| `templates/` | HTML pages |
| `static/style.css` | Styling |

Note: until the database is connected, new donors and requests are lost when the server restarts.

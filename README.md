# Blood Donation System: Agile Project Documents

A Flask and PostgreSQL web application that helps patients find eligible blood donors, post blood requests and see blood stock.

| Folder | Contents |
|---|---|
| `planning/` | Product backlog and sprint plans (Excel), Gantt chart, Trello card list |
| `requirements/` | Requirements document, stakeholder analysis and grid |
| `design/` | UML use case, class, sequence and activity diagrams (PNG) and their sources |
| `testing/` | Test matrix (Excel), `run_tests.py`, `results.json` |
| `report/` | Final report (Word and PDF) |
| `app/` | The application code |

## Run the application
```
cd app
pip install -r requirements.txt
set DB_PASSWORD=your_password      # PowerShell: $env:DB_PASSWORD="your_password"
python app.py
```
Create the database `blood_donation_system` first and run `schema.sql` in it. Open http://127.0.0.1:5000.

## Run the tests
Use a spare database (the script wipes and reloads it):
```
cd app
set DB_NAME=blood_test
set DB_PASSWORD=your_password
python ../testing/run_tests.py
```
Do not commit passwords. Use environment variables (`DATABASE_URL`, `DB_PASSWORD`, `SECRET_KEY`, `ADMIN_PASSWORD`).

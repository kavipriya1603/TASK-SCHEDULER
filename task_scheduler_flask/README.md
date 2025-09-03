# Task Scheduler (Flask)

Features:
- Sign up / Login (Flask-Login)
- Add / Edit / Delete tasks
- Mark complete / not complete
- Set due date and reminder (APScheduler checks every minute)
- Email notification when a task is marked completed
- Background image and clean UI
- SQLite database

## Quickstart

1) Create and activate a virtual environment
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate
```

2) Install requirements
```bash
pip install -r requirements.txt
```

3) Set environment variables for email (Gmail example)
```bash
set SECRET_KEY=change-this
set MAIL_SERVER=smtp.gmail.com
set MAIL_PORT=587
set MAIL_USERNAME=you@gmail.com
set MAIL_PASSWORD=your-app-password
set MAIL_USE_TLS=true
set MAIL_DEFAULT_SENDER=you@gmail.com
```
On PowerShell use `$env:VAR="value"`. On macOS/Linux use `export VAR=value`.

4) Initialize DB (optional, auto-creates on first run too)
```bash
flask --app app.py init-db
```

5) Run
```bash
flask --app app.py run
```
Open http://127.0.0.1:5000

## Notes
- Reminders run every 60 seconds via APScheduler. Keep the app running to process reminders.
- If email env vars are not set, emails will be printed to the console as a mock.
- To change the background image, replace `static/images/background.jpg`.

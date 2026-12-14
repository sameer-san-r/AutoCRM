# AutoCRM

AutoCRM is a Flask and MySQL car dealership CRM. The app includes customer registration and login, admin and customer dashboards, enquiries, test drive requests, feedback, page view tracking, and a chatbot interface.

## Requirements

Install Python and MySQL. Create the `car_dealership_crm` schema using `DBMS.sql`, then install the Python packages listed in `requirements.txt`.

Set configuration in the shell before launching. In PowerShell:

```powershell
$env:FLASK_SECRET_KEY = "<a-long-random-secret>"
$env:ADMIN_SETUP_TOKEN = "<a-long-random-one-time-token>"
$env:DB_HOST = "localhost"
$env:DB_USER = "root"
$env:DB_PASSWORD = "<your-local-mysql-password>"
$env:DB_NAME = "car_dealership_crm"
```

In Command Prompt, use `set NAME=value` for each variable. Use unique random values for `FLASK_SECRET_KEY` and `ADMIN_SETUP_TOKEN`; do not put real values in source files. Both are required for their respective functions. The app exits if `FLASK_SECRET_KEY` is missing.

## First administrator setup

Start the app on a trusted local network. Before starting it for the first time, generate a long random setup token and configure it as `ADMIN_SETUP_TOKEN` in the process environment. Visit `/setup-admin` and submit that token with the desired administrator username and password. The token is checked on the server and is never stored in the database. The first administrator password is stored as a Werkzeug password hash in the `users` table.

Setup is available only while the database has no administrator. The route refuses setup once an administrator exists, including concurrent attempts serialized by a MySQL advisory lock. After creation, remove `ADMIN_SETUP_TOKEN` from the environment and restart the app; `/setup-admin` will remain closed while an administrator exists. Administrator login remains at `/login/admin`.

## Run

```powershell
python -m pip install -r requirements.txt
python app.py
```

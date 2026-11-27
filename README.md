<<<<<<< HEAD
# MediCare Premium UI — Patient + Admin Portal

A local Flask + SQLite appointment booking project with two separate experiences:

- **Patient portal:** register, sign in, browse doctors, request appointments, view appointment status and cancel eligible appointments.
- **Admin portal:** separate sign in, dashboard, add/edit/delete doctors, assign each doctor's clinic/hospital location, review appointments and approve/reject/cancel requests, and view registered patients.

## Requirements
- Python 3.10 or newer
- pip
- Windows, macOS or Linux

## Run on Windows (PowerShell)
Open this project folder in VS Code (the folder containing `app.py`), then run:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

If PowerShell blocks activation, run this once in the same terminal and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

Open `http://127.0.0.1:5000`.

## Run on macOS / Linux
```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

## First-run accounts
- Patient: select **Register** on the website and create your own patient account.
- Admin URL: `http://127.0.0.1:5000/admin/login`
- Initial admin username: `admin`
- Initial admin password: `Admin@12345`

The first-run admin account is created automatically if it does not exist. For a deployment beyond a local classroom demo, set `MEDICARE_ADMIN_USERNAME`, `MEDICARE_ADMIN_PASSWORD`, and `MEDICARE_SECRET_KEY` environment variables to unique values before starting the app. The default credentials are only for local demonstration; change them before exposing the app to a network.

## Admin workflow
1. Sign in at `/admin/login`.
2. Open **Doctors** → **Add doctor**.
3. Enter doctor name, specialization and clinic/hospital location. The location entered by the admin is shown to patients on the doctor card and appointment history.
4. Open **Appointments** to change a request status to Pending, Approved, Rejected or Cancelled.
5. Open **Patients** to view registered patient accounts.

The initial directory contains sample doctors and Dr. Nisha (Ophthalmology), with Srinivas Hospital, Mukka as the clinic location. Admin can edit this location or add other clinic locations for individual doctors.

## Database and existing data
SQLite database is stored in `instance/hospital.db`. On startup, the app creates missing tables and adds the `hospital` column to older doctor tables without deleting existing patient, doctor or appointment rows. Dr. Nisha is inserted only if she is not already present. Back up `instance/hospital.db` before manually changing or replacing it.

## Notes
- This is an educational/local demo, not a production medical records system.
- It does not send real appointment confirmations or connect to a hospital scheduling system.
- The booking slot check is a basic demo check; production deployment needs stronger concurrency handling, CSRF protection, HTTPS, rate limiting and secure secret management.
=======
# MEDICARE-HOSPITAL-MAAGEMENT
Hospital Appointment and Management System
>>>>>>> 505a3efcc3ca9fab768f7141a800d6ff50bf284c

import os
from datetime import datetime, date, timedelta
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, session, flash,
    url_for, abort
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
os.makedirs(os.path.join(BASE_DIR, "instance"), exist_ok=True)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("MEDICARE_SECRET_KEY", "dev-only-change-this-secret")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "instance", "hospital.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=30)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("FLASK_ENV") == "production"
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True, "connect_args": {"timeout": 15}}

db = SQLAlchemy(app)


class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


class Doctor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    specialization = db.Column(db.String(100), nullable=False)
    hospital = db.Column(db.String(150), nullable=False, default="Srinivas Hospital, Mukka")


class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patient.id"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctor.id"), nullable=False)
    date = db.Column(db.String(10), nullable=False)
    time = db.Column(db.String(5), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Pending")
    patient = db.relationship("Patient", backref="appointments")
    doctor = db.relationship("Doctor", backref="appointments")


def patient_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "patient_id" not in session:
            flash("Please log in as a patient to continue.", "error")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "admin_id" not in session:
            flash("Please log in with an administrator account.", "error")
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped


@app.context_processor
def inject_year():
    return {"current_year": datetime.now().year}


@app.route("/health")
def health():
    return {"status": "ok"}, 200


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter valid details. Password must be at least 8 characters.", "error")
            return redirect(url_for("register"))
        if Patient.query.filter_by(email=email).first():
            flash("That email is already registered.", "error")
            return redirect(url_for("register"))
        db.session.add(Patient(name=name, email=email, password=generate_password_hash(password)))
        db.session.commit()
        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        patient = Patient.query.filter_by(email=email).first()
        if patient and check_password_hash(patient.password, password):
            session.clear()
            session.permanent = request.form.get("remember_me") == "on"
            session["user_role"] = "patient"
            session["patient_id"] = patient.id
            session["patient_name"] = patient.name
            return redirect(url_for("dashboard"))
        flash("Invalid patient email or password.", "error")
    return render_template("login.html")


@app.route("/logout", methods=["POST", "GET"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))


@app.route("/dashboard")
@patient_required
def dashboard():
    appointments = Appointment.query.filter_by(patient_id=session["patient_id"]).order_by(Appointment.id.desc()).all()
    return render_template("dashboard.html", appointments=appointments)


@app.route("/doctors")
def doctors():
    doctor_list = Doctor.query.order_by(Doctor.name.asc()).all()
    return render_template("doctors.html", doctors=doctor_list, today=date.today().isoformat())


@app.route("/book/<int:doctor_id>", methods=["POST"])
@patient_required
def book(doctor_id):
    doctor = db.session.get(Doctor, doctor_id)
    if doctor is None:
        abort(404)

    appointment_date_raw = request.form.get("date", "").strip()
    time_raw = request.form.get("time", "").strip()

    try:
        appointment_date = datetime.strptime(appointment_date_raw, "%Y-%m-%d").date()
        appointment_time = datetime.strptime(time_raw, "%H:%M").time()
    except (TypeError, ValueError):
        flash("Please choose a valid appointment date and time.", "error")
        return redirect(url_for("doctors"))

    if appointment_date < date.today():
        flash("Appointment date cannot be in the past.", "error")
        return redirect(url_for("doctors"))
    if not (9 <= appointment_time.hour < 17):
        flash("Appointments are available between 9:00 AM and 4:59 PM.", "error")
        return redirect(url_for("doctors"))

    try:
        existing = Appointment.query.filter_by(
            doctor_id=doctor_id, date=appointment_date.isoformat(), time=appointment_time.strftime("%H:%M")
        ).filter(Appointment.status.notin_(["Cancelled", "Rejected"])).first()
        if existing:
            flash("That doctor already has an appointment at this time. Please choose another slot.", "error")
            return redirect(url_for("doctors"))

        appointment = Appointment(
            patient_id=session["patient_id"], doctor_id=doctor_id,
            date=appointment_date.isoformat(), time=appointment_time.strftime("%H:%M"),
            status="Pending"
        )
        db.session.add(appointment)
        db.session.commit()
    except Exception:
        db.session.rollback()
        app.logger.exception("Appointment booking failed for doctor_id=%s", doctor_id)
        flash("We could not save your appointment. Please try again. If the problem continues, contact the administrator.", "error")
        return redirect(url_for("doctors"))

    flash("Appointment request sent. You can track its status in My appointments.", "success")
    return redirect(url_for("appointments"))

@app.route("/appointments")
@patient_required
def appointments():
    items = Appointment.query.filter_by(patient_id=session["patient_id"]).order_by(Appointment.id.desc()).all()
    return render_template("appointments.html", appointments=items)


@app.route("/cancel/<int:appointment_id>", methods=["POST"])
@patient_required
def cancel(appointment_id):
    item = db.session.get(Appointment, appointment_id)
    if not item or item.patient_id != session["patient_id"]:
        abort(404)
    if item.status in ("Pending", "Approved"):
        item.status = "Cancelled"
        db.session.commit()
        flash("Appointment cancelled.", "success")
    else:
        flash("This appointment can no longer be cancelled.", "error")
    return redirect(url_for("appointments"))


# ----------------------------- ADMIN AREA -----------------------------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if "admin_id" in session:
        return redirect(url_for("admin_dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = Admin.query.filter_by(username=username).first()
        if admin and check_password_hash(admin.password, password):
            session.clear()
            session.permanent = request.form.get("remember_me") == "on"
            session["user_role"] = "admin"
            session["admin_id"] = admin.id
            session["admin_username"] = admin.username
            return redirect(url_for("admin_dashboard"))
        flash("Incorrect administrator username or password.", "error")
    return render_template("admin_login.html")


@app.route("/admin/logout", methods=["POST"])
@admin_required
def admin_logout():
    session.clear()
    flash("Administrator signed out.", "success")
    return redirect(url_for("admin_login"))


@app.route("/admin")
@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    return render_template(
        "admin_dashboard.html",
        patient_count=Patient.query.count(),
        doctor_count=Doctor.query.count(),
        appointment_count=Appointment.query.count(),
        pending_count=Appointment.query.filter_by(status="Pending").count(),
        recent=Appointment.query.order_by(Appointment.id.desc()).limit(6).all()
    )


@app.route("/admin/doctors")
@admin_required
def admin_doctors():
    return render_template("admin_doctors.html", doctors=Doctor.query.order_by(Doctor.name.asc()).all())


@app.route("/admin/doctors/add", methods=["GET", "POST"])
@admin_required
def admin_add_doctor():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        specialization = request.form.get("specialization", "").strip()
        hospital = request.form.get("hospital", "").strip()
        if not name or not specialization or not hospital:
            flash("Doctor name, specialization and clinic location are required.", "error")
            return render_template("doctor_form.html", doctor=None, page_title="Add doctor")
        db.session.add(Doctor(name=name, specialization=specialization, hospital=hospital))
        db.session.commit()
        flash(f"{name} was added to the doctor directory.", "success")
        return redirect(url_for("admin_doctors"))
    return render_template("doctor_form.html", doctor=None, page_title="Add doctor")


@app.route("/admin/doctors/<int:doctor_id>/edit", methods=["GET", "POST"])
@admin_required
def admin_edit_doctor(doctor_id):
    doctor = db.session.get(Doctor, doctor_id)
    if not doctor:
        abort(404)
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        specialization = request.form.get("specialization", "").strip()
        hospital = request.form.get("hospital", "").strip()
        if not name or not specialization or not hospital:
            flash("All doctor fields are required.", "error")
        else:
            doctor.name, doctor.specialization, doctor.hospital = name, specialization, hospital
            db.session.commit()
            flash("Doctor details updated.", "success")
            return redirect(url_for("admin_doctors"))
    return render_template("doctor_form.html", doctor=doctor, page_title="Edit doctor")


@app.route("/admin/doctors/<int:doctor_id>/delete", methods=["POST"])
@admin_required
def admin_delete_doctor(doctor_id):
    doctor = db.session.get(Doctor, doctor_id)
    if not doctor:
        abort(404)
    if Appointment.query.filter_by(doctor_id=doctor_id).first():
        flash("This doctor has appointment records and cannot be deleted. You can edit the listing instead.", "error")
    else:
        db.session.delete(doctor)
        db.session.commit()
        flash("Doctor deleted.", "success")
    return redirect(url_for("admin_doctors"))


@app.route("/admin/appointments")
@admin_required
def admin_appointments():
    items = Appointment.query.order_by(Appointment.id.desc()).all()
    return render_template("admin_appointments.html", appointments=items)


@app.route("/admin/appointments/<int:appointment_id>/status", methods=["POST"])
@admin_required
def admin_update_appointment(appointment_id):
    item = db.session.get(Appointment, appointment_id)
    if not item:
        abort(404)
    new_status = request.form.get("status", "")
    allowed = {"Pending", "Approved", "Rejected", "Cancelled"}
    if new_status not in allowed:
        flash("Invalid appointment status.", "error")
    else:
        item.status = new_status
        db.session.commit()
        flash(f"Appointment #{item.id} updated to {new_status}.", "success")
    return redirect(url_for("admin_appointments"))


@app.route("/admin/patients")
@admin_required
def admin_patients():
    patients = Patient.query.order_by(Patient.id.desc()).all()
    return render_template("admin_patients.html", patients=patients)


# ----------------------------- DATABASE SETUP -----------------------------
def initialize_database():
    with app.app_context():
        db.create_all()
        # Add the clinic column to older databases without dropping existing data.
        columns = {row[1] for row in db.session.execute(db.text("PRAGMA table_info(doctor)"))}
        if "hospital" not in columns:
            db.session.execute(db.text(
                "ALTER TABLE doctor ADD COLUMN hospital VARCHAR(150) NOT NULL "
                "DEFAULT 'Srinivas Hospital, Mukka'"
            ))
            db.session.commit()
        # Repair legacy appointment tables where status was nullable.
        # Existing rows are preserved; missing statuses are normalized.
        db.session.execute(db.text(
            "UPDATE appointment SET status = 'Pending' "
            "WHERE status IS NULL OR TRIM(status) = ''"
        ))
        db.session.commit()
        # Seed starter doctors only if the directory is empty.
        if Doctor.query.count() == 0:
            db.session.add_all([
                Doctor(name="Dr. Arjun", specialization="Cardiology", hospital="Srinivas Hospital, Mukka"),
                Doctor(name="Dr. Priya", specialization="Dermatology", hospital="Srinivas Hospital, Mukka"),
                Doctor(name="Dr. Rahul", specialization="Neurology", hospital="Srinivas Hospital, Mukka"),
                Doctor(name="Dr. Sneha", specialization="Pediatrics", hospital="Srinivas Hospital, Mukka"),
                Doctor(name="Dr. Kiran", specialization="General Medicine", hospital="Srinivas Hospital, Mukka"),
            ])
            db.session.commit()
        # Fill blank clinic values and preserve existing doctor records.
        for doctor in Doctor.query.all():
            if not doctor.hospital:
                doctor.hospital = "Srinivas Hospital, Mukka"
        # Add Dr. Nisha once; do not duplicate her if already present.
        nisha = Doctor.query.filter(db.func.lower(Doctor.name) == "dr. nisha").first()
        if not nisha:
            db.session.add(Doctor(
                name="Dr. Nisha", specialization="Ophthalmology",
                hospital="Srinivas Hospital, Mukka"
            ))
        else:
            nisha.specialization = "Ophthalmology"
            if not nisha.hospital:
                nisha.hospital = "Srinivas Hospital, Mukka"
        db.session.commit()
        # First-run admin account. Override these using environment variables before deployment.
        admin_username = os.environ.get("MEDICARE_ADMIN_USERNAME", "admin")
        admin_password = os.environ.get("MEDICARE_ADMIN_PASSWORD", "Admin@12345")
        admin = Admin.query.filter_by(username=admin_username).first()
        if not admin:
            db.session.add(Admin(username=admin_username, password=generate_password_hash(admin_password)))
            db.session.commit()


initialize_database()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=os.environ.get("FLASK_DEBUG") == "1")

from urllib.parse import urljoin, urlparse
import time

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Admin, Student, StudentProfile


auth_bp = Blueprint("auth", __name__)
LOGIN_FAILURES = {}
LOGIN_LOCK_SECONDS = 30


def _login_allowed(email):
    key = email.casefold()
    failures, locked_until = LOGIN_FAILURES.get(key, (0, 0))
    now = time.monotonic()
    if now < locked_until:
        return False
    LOGIN_FAILURES[key] = (failures, 0)
    return True


def _record_login_failure(email):
    key = email.casefold()
    failures, locked_until = LOGIN_FAILURES.get(key, (0, 0))
    failures += 1
    LOGIN_FAILURES[key] = (
        failures,
        time.monotonic() + LOGIN_LOCK_SECONDS if failures >= 5 else 0,
    )


def _clear_login_failures(email):
    LOGIN_FAILURES.pop(email.casefold(), None)


def _safe_next_url(target):
    if not target:
        return None
    host_url = urlparse(request.host_url)
    redirect_url = urlparse(urljoin(request.host_url, target))
    if redirect_url.scheme in {"http", "https"} and host_url.netloc == redirect_url.netloc:
        return target
    return None


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        data = {key: request.form.get(key, "").strip() for key in [
            "full_name", "username", "email", "mobile", "college_name", "degree", "department", "graduation_year",
        ]}
        password = request.form.get("password", "")
        try:
            year = int(data["graduation_year"])
        except ValueError:
            year = 0
        if not all(data.values()) or not password:
            flash("Please complete every field.", "error")
        elif len(password) < 8:
            flash("Use a password with at least 8 characters.", "error")
        elif "@" not in data["email"] or "." not in data["email"].split("@")[-1]:
            flash("Enter a valid email address.", "error")
        elif year < 2000 or year > 2100:
            flash("Enter a valid graduation year.", "error")
        elif Student.query.filter((Student.email == data["email"].lower()) | (Student.username == data["username"])).first():
            flash("That email or username is already registered.", "error")
        else:
            student = Student(**data)
            student.email = data["email"].lower()
            student.graduation_year = year
            student.set_password(password)
            student.profile = StudentProfile()
            db.session.add(student)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash("That email or username is already registered.", "error")
            else:
                session.clear()
                session.update(user_id=student.id, role="student", user_name=student.full_name)
                flash("Your account is ready. Let's build your career plan.", "success")
                return redirect(_safe_next_url(request.args.get("next")) or url_for("student.dashboard"))
    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        if not _login_allowed(email):
            flash("Too many login attempts. Try again after 30 seconds.", "error")
            return render_template("auth/login.html", admin=False)
        student = Student.query.filter_by(email=email).first()
        if student and student.check_password(request.form.get("password", "")):
            _clear_login_failures(email)
            session.clear()
            session.update(user_id=student.id, role="student", user_name=student.full_name)
            return redirect(_safe_next_url(request.args.get("next")) or url_for("student.dashboard"))
        _record_login_failure(email)
        flash("Email or password is incorrect.", "error")
    return render_template("auth/login.html", admin=False)


@auth_bp.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        if not _login_allowed(email):
            flash("Too many login attempts. Try again after 30 seconds.", "error")
            return render_template("auth/login.html", admin=True)
        admin = Admin.query.filter_by(email=email).first()
        if admin and admin.check_password(request.form.get("password", "")):
            _clear_login_failures(email)
            session.clear()
            session.update(user_id=admin.id, role="admin", user_name=admin.name)
            return redirect(_safe_next_url(request.args.get("next")) or url_for("admin.dashboard"))
        _record_login_failure(email)
        flash("Email or password is incorrect.", "error")
    return render_template("auth/login.html", admin=True)


@auth_bp.post("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("main.index"))

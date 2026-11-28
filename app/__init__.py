import os
from pathlib import Path
from datetime import timedelta

import click
from dotenv import load_dotenv
from flask import Flask, abort, redirect, request, session, url_for
from flask_wtf.csrf import CSRFProtect

from app.extensions import db

csrf = CSRFProtect()


def create_app(test_config=None):
    project_root = Path(__file__).resolve().parent.parent
    load_dotenv(project_root / ".env")
    app = Flask(__name__, instance_relative_config=True)
    database_url = os.getenv("DATABASE_URL")
    if database_url and database_url.startswith("mysql://"):
        database_url = "mysql+pymysql://" + database_url[len("mysql://"):]
    allow_local_sqlite = os.getenv("ALLOW_LOCAL_SQLITE", "0") == "1"
    if test_config is None:
        valid_mysql = database_url and database_url.startswith("mysql+pymysql://")
        valid_local_sqlite = (
            allow_local_sqlite
            and database_url
            and database_url.startswith("sqlite:///")
        )
        if not valid_mysql and not valid_local_sqlite:
            raise RuntimeError(
                "Database configuration required: set MySQL in DATABASE_URL, "
                "or use sqlite:///smart_placement.db with ALLOW_LOCAL_SQLITE=1 "
                "for local development."
            )
    secret_key = os.getenv("SECRET_KEY")
    if test_config is None and (not secret_key or secret_key == "replace-with-a-long-random-secret"):
        raise RuntimeError("SECRET_KEY configuration required: set a strong SECRET_KEY.")
    app.config.from_mapping(
        SECRET_KEY=secret_key if secret_key else "test-only-secret",
        OPENAI_API_KEY=os.getenv("OPENAI_API_KEY", ""),
        OPENAI_MODEL=os.getenv("OPENAI_MODEL", "gpt-6-luna"),
        ADZUNA_APP_ID=os.getenv("ADZUNA_APP_ID", ""),
        ADZUNA_APP_KEY=os.getenv("ADZUNA_APP_KEY", ""),
        ADZUNA_COUNTRY=os.getenv("ADZUNA_COUNTRY", "in"),
        SQLALCHEMY_DATABASE_URI=database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "0") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        UPLOAD_FOLDER=os.getenv("UPLOAD_FOLDER", str(Path(app.instance_path) / "resumes")),
        MAX_CONTENT_LENGTH=int(os.getenv("MAX_CONTENT_LENGTH", 5 * 1024 * 1024)),
    )
    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    csrf.init_app(app)

    from app.models import Admin, Application, CareerRole, Course, CourseProgress, Internship, Job, Skill, Student, StudentProfile, StudentSkill  # noqa: F401
    from app.routes.admin import admin_bp
    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.student import student_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(student_bp, url_prefix="/student")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    @app.before_request
    def require_role():
        endpoint = request.endpoint or ""
        if endpoint.startswith("student.") and session.get("role") != "student":
            if session.get("role") == "admin":
                abort(403)
            return redirect(url_for("auth.login", next=request.path))
        if endpoint.startswith("admin.") and session.get("role") != "admin":
            if session.get("role") == "student":
                abort(403)
            return redirect(url_for("auth.admin_login", next=request.path))

    @app.cli.command("init-db")
    def init_db_command():
        """Create all tables and insert starter catalog data."""
        from app.seed import seed_database
        from sqlalchemy import inspect, text

        db.create_all()

        application_columns = {
            column["name"] for column in inspect(db.engine).get_columns("applications")
        }
        with db.engine.begin() as connection:
            for name, column_type in [
                ("applicant_name", "VARCHAR(120)"),
                ("applicant_email", "VARCHAR(120)"),
                ("applicant_mobile", "VARCHAR(20)"),
                ("cover_letter", "TEXT"),
            ]:
                if name not in application_columns:
                    connection.execute(text(
                        f"ALTER TABLE applications ADD COLUMN {name} {column_type}"
                    ))
        if db.engine.dialect.name == "sqlite":
            profile_columns = {
                column["name"]
                for column in inspect(db.engine).get_columns("student_profiles")
            }
            with db.engine.begin() as connection:
                if "cgpa" not in profile_columns:
                    connection.execute(text(
                        "ALTER TABLE student_profiles ADD COLUMN cgpa NUMERIC"
                    ))
                if "percentage" not in profile_columns:
                    connection.execute(text(
                        "ALTER TABLE student_profiles ADD COLUMN percentage NUMERIC"
                    ))
        seed_database()
        click.echo("Database tables and starter catalog are ready.")

    @app.cli.command("create-admin")
    @click.option("--name", prompt=True)
    @click.option("--email", prompt=True)
    @click.password_option()
    def create_admin_command(name, email, password):
        """Create an administrator account."""
        from app.models import Admin

        if Admin.query.filter_by(email=email.strip().lower()).first():
            raise click.ClickException("An admin with this email already exists.")
        admin = Admin(name=name.strip(), email=email.strip().lower())
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo("Administrator account created.")

    @app.errorhandler(413)
    def file_too_large(_error):
        from flask import flash

        flash("Resume must be 5 MB or smaller.", "error")
        return redirect(request.referrer or url_for("student.profile"))

    return app

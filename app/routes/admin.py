from datetime import datetime

import pandas as pd
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, send_from_directory, url_for
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError

from app.constants import APPLICATION_STATUSES
from app.extensions import db
from app.models import Application, CareerRole, Course, Internship, Job, Skill, Student

admin_bp = Blueprint("admin", __name__)
MANAGED_MODELS = {"skills": Skill, "roles": CareerRole, "courses": Course, "jobs": Job, "internships": Internship}


def _date_field(name):
    value = request.form.get(name, "").strip()
    return datetime.strptime(value, "%Y-%m-%d").date() if value else None


@admin_bp.get("/")
def dashboard():
    selected = db.session.query(Application.student_id).filter_by(status="Selected").distinct().count()
    total = Student.query.count()
    status_counts = dict(
        db.session.query(Application.status, func.count(Application.id))
        .group_by(Application.status)
        .all()
    )
    return render_template(
        "admin/dashboard.html", student_count=total, job_count=Job.query.count(),
        internship_count=Internship.query.count(), application_count=Application.query.count(),
        selected_count=selected, placement_rate=round(selected / total * 100) if total else 0,
        recent=Application.query.order_by(Application.applied_at.desc()).limit(8).all(),
        status_counts=status_counts, statuses=APPLICATION_STATUSES,
    )


@admin_bp.get("/students")
def students():
    query = request.args.get("q", "").strip()
    records = Student.query.order_by(Student.created_at.desc())
    if query:
        pattern = f"%{query}%"
        records = records.filter(or_(Student.full_name.ilike(pattern), Student.email.ilike(pattern), Student.college_name.ilike(pattern)))
    return render_template("admin/students.html", students=records.all(), query=query)


@admin_bp.get("/students/<int:student_id>/resume")
def download_student_resume(student_id):
    student = db.session.get(Student, student_id)
    if not student or not student.profile or not student.profile.resume_filename:
        abort(404)
    return send_from_directory(
        current_app.config["UPLOAD_FOLDER"],
        student.profile.resume_filename,
        as_attachment=True,
    )


@admin_bp.post("/students/<int:student_id>/delete")
def delete_student(student_id):
    student = db.session.get(Student, student_id)
    if not student:
        abort(404)
    db.session.delete(student)
    db.session.commit()
    flash("Student account and associated records removed.", "success")
    return redirect(url_for("admin.students"))


@admin_bp.route("/manage/<string:kind>", methods=["GET", "POST"])
def manage(kind):
    model = MANAGED_MODELS.get(kind)
    if model is None:
        abort(404)
    if request.method == "POST":
        try:
            record = _create_record(kind)
            db.session.add(record)
            db.session.commit()
        except (ValueError, IntegrityError) as error:
            db.session.rollback()
            flash("Could not save this record. Check required fields and make sure names are unique.", "error")
        else:
            flash("Record created.", "success")
        return redirect(url_for("admin.manage", kind=kind))
    records = model.query.order_by(model.id.desc()).all()
    return render_template("admin/manage.html", kind=kind, records=records, skills=Skill.query.order_by(Skill.name).all())


def _create_record(kind):
    form = request.form
    if kind == "skills":
        name = form.get("name", "").strip()
        if not name:
            raise ValueError("Name required")
        return Skill(name=name, category=form.get("category", "Technical").strip() or "Technical")
    if kind == "roles":
        role = CareerRole(title=form.get("title", "").strip(), description=form.get("description", "").strip())
        role.skills = [skill for skill in (db.session.get(Skill, value) for value in form.getlist("skill_ids")) if skill]
        if not role.title:
            raise ValueError("Title required")
        return role
    if kind == "courses":
        title = form.get("title", "").strip()
        url = form.get("url", "").strip()
        if not title or not url:
            raise ValueError("Title and course URL required")
        return Course(title=title, skill_id=form.get("skill_id", type=int) or None,
                      description=form.get("description", "").strip(), level=form.get("level", "Beginner"), url=url)
    if kind in {"jobs", "internships"}:
        title = form.get("title", "").strip()
        company_name = form.get("company_name", "").strip()
        description = form.get("description", "").strip()
        location = form.get("location", "").strip()
        if not all([title, company_name, description, location]):
            raise ValueError("Required opportunity fields missing")
        skills = [skill for skill in (db.session.get(Skill, value) for value in form.getlist("skill_ids")) if skill]
        common = dict(company_name=company_name, title=title, description=description, location=location,
                      eligibility=form.get("eligibility", "").strip(), deadline=_date_field("deadline"),
                      application_url=form.get("application_url", "").strip(), skills=skills)
        if kind == "jobs":
            return Job(**common, salary=form.get("salary", "Not disclosed").strip(), experience=form.get("experience", "Fresher").strip())
        return Internship(**common, duration=form.get("duration", "").strip(), stipend=form.get("stipend", "Unpaid").strip())


@admin_bp.route("/manage/<string:kind>/<int:record_id>/edit", methods=["GET", "POST"])
def edit_record(kind, record_id):
    model = MANAGED_MODELS.get(kind)
    if model is None:
        abort(404)
    record = db.session.get(model, record_id)
    if not record:
        abort(404)
    if request.method == "POST":
        try:
            _update_record(record, kind)
            db.session.commit()
        except (ValueError, IntegrityError):
            db.session.rollback()
            flash("Could not update this record. Check required fields and unique names.", "error")
        else:
            flash("Record updated.", "success")
        return redirect(url_for("admin.manage", kind=kind))
    return render_template("admin/edit.html", kind=kind, record=record, skills=Skill.query.order_by(Skill.name).all())


def _update_record(record, kind):
    form = request.form
    if kind == "skills":
        record.name = form.get("name", "").strip()
        record.category = form.get("category", "Technical").strip() or "Technical"
        if not record.name:
            raise ValueError("Name required")
    elif kind == "roles":
        record.title = form.get("title", "").strip()
        record.description = form.get("description", "").strip()
        record.skills = [skill for skill in (db.session.get(Skill, value) for value in form.getlist("skill_ids")) if skill]
        if not record.title:
            raise ValueError("Title required")
    elif kind == "courses":
        record.title = form.get("title", "").strip()
        record.skill_id = form.get("skill_id", type=int) or None
        record.description = form.get("description", "").strip()
        record.level = form.get("level", "Beginner")
        record.url = form.get("url", "").strip()
        if not record.title or not record.url:
            raise ValueError("Title and course URL required")
    else:
        for field in ["title", "company_name", "description", "location"]:
            value = form.get(field, "").strip()
            if not value:
                raise ValueError(f"{field} required")
            setattr(record, field, value)
        record.eligibility = form.get("eligibility", "").strip()
        record.deadline = _date_field("deadline")
        record.application_url = form.get("application_url", "").strip()
        record.skills = [skill for skill in (db.session.get(Skill, value) for value in form.getlist("skill_ids")) if skill]
        if kind == "jobs":
            record.salary = form.get("salary", "Not disclosed").strip()
            record.experience = form.get("experience", "Fresher").strip()
        else:
            record.duration = form.get("duration", "").strip()
            record.stipend = form.get("stipend", "Unpaid").strip()


@admin_bp.post("/manage/<string:kind>/<int:record_id>/delete")
def delete_record(kind, record_id):
    model = MANAGED_MODELS.get(kind)
    if model is None:
        abort(404)
    record = db.session.get(model, record_id)
    if not record:
        abort(404)
    db.session.delete(record)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("This record is in use and could not be deleted.", "error")
    else:
        flash("Record deleted.", "success")
    return redirect(url_for("admin.manage", kind=kind))


@admin_bp.get("/applications")
def applications():
    records = Application.query.order_by(Application.applied_at.desc()).all()
    return render_template("admin/applications.html", applications=records, statuses=APPLICATION_STATUSES)


@admin_bp.post("/applications/<int:application_id>/status")
def update_application(application_id):
    application = db.session.get(Application, application_id)
    if not application:
        abort(404)
    status = request.form.get("status")
    if status not in APPLICATION_STATUSES:
        flash("Choose a valid application status.", "error")
    else:
        application.status = status
        db.session.commit()
        flash("Application status updated.", "success")
    return redirect(url_for("admin.applications"))


@admin_bp.get("/reports")
def reports():
    students = Student.query.all()
    applications = Application.query.all()
    skill_counts = {}
    for student in students:
        for link in student.skills:
            skill_counts[link.skill.name] = skill_counts.get(link.skill.name, 0) + 1
    status_counts = pd.Series([item.status for item in applications], dtype="object").value_counts().to_dict()
    selected_students = len({item.student_id for item in applications if item.status == "Selected"})
    opportunity_counts = {"Jobs": sum(bool(item.job_id) for item in applications), "Internships": sum(bool(item.internship_id) for item in applications)}
    role_values = []
    for student in students:
        role = student.profile.career_role if student.profile else None
        if role and role.skills:
            owned = {link.skill_id for link in student.skills}
            role_values.append(round(sum(skill.id in owned for skill in role.skills) / len(role.skills) * 100))
    readiness_bins = {"0-24%": 0, "25-49%": 0, "50-74%": 0, "75-100%": 0}
    for value in role_values:
        bucket = "0-24%" if value < 25 else "25-49%" if value < 50 else "50-74%" if value < 75 else "75-100%"
        readiness_bins[bucket] += 1
    return render_template(
        "admin/reports.html", skill_labels=list(skill_counts), skill_values=list(skill_counts.values()),
        status_labels=list(status_counts), status_values=list(status_counts.values()),
        opportunity_labels=list(opportunity_counts), opportunity_values=list(opportunity_counts.values()),
        readiness_labels=list(readiness_bins), readiness_values=list(readiness_bins.values()),
        selected_count=status_counts.get("Selected", 0), selected_student_count=selected_students,
        student_count=len(students),
    )

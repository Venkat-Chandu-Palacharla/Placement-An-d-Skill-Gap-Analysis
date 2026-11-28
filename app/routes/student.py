from pathlib import Path
import time
from uuid import uuid4
import zipfile

from flask import Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, send_from_directory, session, url_for
from sqlalchemy.exc import IntegrityError
from werkzeug.utils import secure_filename

from app.constants import APPLICATION_STATUSES
from app.extensions import db
from app.models import Application, CareerRole, Course, CourseProgress, Internship, Job, Skill, Student, StudentProfile, StudentSkill, utc_now
from app.services.matching import match_percentage
from app.services.career_chatbot import ChatbotNotConfigured, ChatbotServiceError, generate_reply
from app.services.job_sources import JobProviderError, JobProviderNotConfigured, search_adzuna_jobs, search_remotive_jobs
from app.services.recommendations import recommend_courses
from app.services.resume_skills import extract_resume_data, find_resume_skills
from app.services.skill_gap import analyze_skill_gap

student_bp = Blueprint("student", __name__)
ALLOWED_RESUME_EXTENSIONS = {"pdf", "doc", "docx"}


def current_student():
    return db.session.get(Student, session["user_id"])


def _get_student_skill(student, link_id):
    link = StudentSkill.query.filter_by(id=link_id, student_id=student.id).first_or_404()
    return link


def _valid_resume(upload):
    filename = secure_filename(upload.filename)
    extension = Path(filename).suffix.lower().lstrip(".")
    if extension not in ALLOWED_RESUME_EXTENSIONS:
        return None, "Upload a PDF, DOC, or DOCX resume."

    upload.stream.seek(0)
    header = upload.stream.read(8)
    upload.stream.seek(0)
    if extension == "pdf" and not header.startswith(b"%PDF-"):
        return None, "The PDF file is invalid or corrupted."
    if extension == "doc" and header[:8] != b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        return None, "The DOC file is invalid or corrupted."
    if extension == "docx":
        try:
            upload.stream.seek(0)
            with zipfile.ZipFile(upload.stream) as archive:
                if "[Content_Types].xml" not in archive.namelist() or not any(
                    name.startswith("word/") for name in archive.namelist()
                ):
                    raise zipfile.BadZipFile
        except (zipfile.BadZipFile, OSError):
            return None, "The DOCX file is invalid or corrupted."
        upload.stream.seek(0)
    return filename, None


def _add_resume_skills(student, filename, content):
    """Extract resume details, fill blank profile fields, and add catalog skills."""
    result = {"added_skills": [], "detected_skills": [], "updated_fields": [], "warning": None}
    try:
        profile_data = extract_resume_data(filename, content)
        detected = find_resume_skills(filename, content, Skill.query.order_by(Skill.name).all())
    except Exception as error:
        current_app.logger.warning("Could not extract resume text: %s", error)
        result["warning"] = "Resume text could not be read. Check that the file is valid and unencrypted."
        return result

    result["detected_skills"] = detected
    existing_ids = {link.skill_id for link in student.skills}
    new_skills = [skill for skill in detected if skill.id not in existing_ids]
    for skill in new_skills:
        db.session.add(StudentSkill(student=student, skill=skill, proficiency="Beginner"))
    result["added_skills"] = new_skills

    student_fields = {
        "full_name": "Name", "email": "Email", "mobile": "Phone", "college_name": "College",
        "degree": "Degree", "department": "Department", "graduation_year": "Graduation year",
    }
    profile_fields = {
        "bio": "Summary", "projects": "Projects", "certifications": "Certifications",
        "cgpa": "CGPA", "percentage": "Percentage",
    }
    for field, label in student_fields.items():
        value = profile_data.get(field)
        current_value = getattr(student, field)
        if value is not None and (current_value is None or not str(current_value).strip()):
            setattr(student, field, value)
            result["updated_fields"].append(label)
    if not student.profile:
        student.profile = StudentProfile()
    for field, label in profile_fields.items():
        value = profile_data.get(field)
        current_value = getattr(student.profile, field)
        if value is not None and (current_value is None or not str(current_value).strip()):
            setattr(student.profile, field, value)
            result["updated_fields"].append(label)

    if not detected:
        result["warning"] = "No catalog skills were found in the resume text. Scanned PDFs need OCR."
    return result


def _save_resume_and_extract_skills(student, upload, filename):
    """Save a validated resume and add any newly identified catalog skills."""
    content = upload.read()
    extension = Path(filename).suffix.lower().lstrip(".")
    stored_name = f"{student.id}-{uuid4().hex}.{extension}"
    (Path(current_app.config["UPLOAD_FOLDER"]) / stored_name).write_bytes(content)
    student.profile.resume_filename = stored_name
    return _add_resume_skills(student, filename, content)


def _resume_result_message(student, result):
    parts = []
    added = result["added_skills"]
    detected = result["detected_skills"]
    if added:
        names = ", ".join(skill.name for skill in added[:10])
        more = f" and {len(added) - 10} more" if len(added) > 10 else ""
        parts.append(f"Added {len(added)} skills: {names}{more}.")
    elif detected:
        parts.append("All detected skills were already in your profile.")
    if result["updated_fields"]:
        parts.append("Filled profile fields: " + ", ".join(result["updated_fields"]) + ".")
    role = student.profile.career_role if student.profile else None
    if role:
        gap = analyze_skill_gap(student, role)
        parts.append(f"Skill-gap readiness for {role.title} is now {gap['readiness']}%.")
    else:
        parts.append("Choose a career goal to see your skill-gap analysis.")
    if result["warning"]:
        parts.append(result["warning"])
    return " ".join(parts)


@student_bp.get("/chat")
def career_chat():
    return render_template("student/chat.html")


@student_bp.post("/chat")
def career_chat_message():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Send a chat message as JSON."), 400
    message = payload.get("message")
    if not isinstance(message, str) or not message.strip() or len(message) > 1500:
        return jsonify(error="Enter a message of 1 to 1,500 characters."), 400

    history = payload.get("history", [])
    if not isinstance(history, list):
        return jsonify(error="Chat history is invalid. Start a new conversation."), 400
    safe_history = []
    for item in history[-12:]:
        if not isinstance(item, dict) or item.get("role") not in {"user", "assistant"}:
            return jsonify(error="Chat history is invalid. Start a new conversation."), 400
        content = item.get("content")
        if not isinstance(content, str) or len(content) > 1500:
            return jsonify(error="Chat history is too long. Start a new conversation."), 400
        safe_history.append({"role": item["role"], "content": content})

    if not current_app.config.get("OPENAI_API_KEY", "").strip():
        return jsonify(error="The career assistant is not configured yet. Add OPENAI_API_KEY to the server environment."), 503

    now = int(time.time())
    recent = [stamp for stamp in session.get("career_chat_times", []) if now - stamp < 3600]
    if len(recent) >= 20:
        return jsonify(error="Chat limit reached for this hour. Please try again later."), 429
    if recent and now - recent[-1] < 2:
        return jsonify(error="Please wait a moment before sending another message."), 429
    recent.append(now)
    session["career_chat_times"] = recent

    try:
        reply = generate_reply(current_student(), safe_history, message.strip())
    except ChatbotNotConfigured:
        return jsonify(error="The career assistant is not configured yet."), 503
    except ChatbotServiceError:
        return jsonify(error="The career assistant could not respond right now. Please try again shortly."), 502
    return jsonify(reply=reply)


@student_bp.get("/")
def dashboard():
    student = current_student()
    skills = student.skills
    skill_names = [link.skill.name for link in skills]
    role = student.profile.career_role if student.profile else None
    gap = analyze_skill_gap(student, role) if role else None
    jobs = Job.query.filter_by(active=True).order_by(Job.created_at.desc()).limit(5).all()
    internships = Internship.query.filter_by(active=True).order_by(Internship.created_at.desc()).limit(3).all()
    job_matches = sorted(((job, match_percentage(skill_names, job.skills)) for job in jobs), key=lambda item: item[1], reverse=True)
    internship_matches = sorted(((item, match_percentage(skill_names, item.skills)) for item in internships), key=lambda item: item[1], reverse=True)
    recent_apps = Application.query.filter_by(student_id=student.id).order_by(Application.applied_at.desc()).limit(4).all()
    course_suggestions = []
    if gap and gap["missing"]:
        grouped_courses = recommend_courses(student, gap["missing"])
        course_suggestions = [
            course
            for skill in gap["missing"]
            for course in grouped_courses.get(skill.id, [])
        ][:3]
    return render_template(
        "student/dashboard.html", student=student, skills=skills, gap=gap, role=role,
        jobs=job_matches, internships=internship_matches, recent_apps=recent_apps,
        course_suggestions=course_suggestions,
        chart_labels=[link.skill.name for link in skills],
        chart_values=[{"Beginner": 1, "Intermediate": 2, "Advanced": 3}.get(link.proficiency, 1) for link in skills],
    )


@student_bp.route("/profile", methods=["GET", "POST"])
def profile():
    student = current_student()
    if not student.profile:
        student.profile = StudentProfile()
        db.session.flush()
    if request.method == "POST":
        fields = ["full_name", "username", "mobile", "college_name", "degree", "department"]
        for field in fields:
            value = request.form.get(field, "").strip()
            if not value:
                flash("Please complete all required profile fields.", "error")
                break
            setattr(student, field, value)
        else:
            student.profile.bio = request.form.get("bio", "").strip()
            student.profile.projects = request.form.get("projects", "").strip()
            student.profile.certifications = request.form.get("certifications", "").strip()
            cgpa = request.form.get("cgpa", "").strip()
            percentage = request.form.get("percentage", "").strip()
            try:
                student.profile.cgpa = float(cgpa) if cgpa else None
                student.profile.percentage = float(percentage) if percentage else None
            except ValueError:
                flash("CGPA and percentage must be valid numbers.", "error")
                return redirect(url_for("student.profile"))
            if student.profile.cgpa is not None and not 0 <= float(student.profile.cgpa) <= 10:
                flash("CGPA must be between 0 and 10.", "error")
                return redirect(url_for("student.profile"))
            if student.profile.percentage is not None and not 0 <= float(student.profile.percentage) <= 100:
                flash("Percentage must be between 0 and 100.", "error")
                return redirect(url_for("student.profile"))
            role_id = request.form.get("career_role_id", type=int)
            student.profile.career_role = db.session.get(CareerRole, role_id) if role_id else None
            year = request.form.get("graduation_year", type=int)
            if year and 2000 <= year <= 2100:
                student.graduation_year = year
            upload = request.files.get("resume")
            if upload and upload.filename:
                _original_filename, resume_error = _valid_resume(upload)
                if resume_error:
                    flash(resume_error, "error")
                    return redirect(url_for("student.profile"))
                resume_result = _save_resume_and_extract_skills(student, upload, _original_filename)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash("That username is already in use.", "error")
            else:
                session["user_name"] = student.full_name
                if upload and upload.filename:
                    category = "info" if resume_result["warning"] else "success"
                    flash(_resume_result_message(student, resume_result), category)
                else:
                    flash("Profile updated.", "success")
                return redirect(url_for("student.profile"))
    return render_template("student/profile.html", student=student, roles=CareerRole.query.order_by(CareerRole.title).all())


@student_bp.post("/resume/upload")
def upload_resume():
    student = current_student()
    if not student.profile:
        student.profile = StudentProfile()
        db.session.flush()
    upload = request.files.get("resume")
    if not upload or not upload.filename:
        flash("Choose a resume file to upload.", "error")
        return redirect(url_for("student.dashboard"))
    filename, error = _valid_resume(upload)
    if error:
        flash(error, "error")
        return redirect(url_for("student.dashboard"))
    try:
        result = _save_resume_and_extract_skills(student, upload, filename)
        db.session.commit()
    except (ValueError, OSError, zipfile.BadZipFile) as error:
        db.session.rollback()
        current_app.logger.warning("Could not extract resume text: %s", error)
        flash("The resume could not be read. Please try a text-based PDF or DOCX.", "error")
        return redirect(url_for("student.dashboard"))
    category = "info" if result["warning"] else "success"
    flash(_resume_result_message(student, result), category)
    return redirect(url_for("student.dashboard"))


@student_bp.post("/resume/analyze")
def analyze_saved_resume():
    student = current_student()
    filename = student.profile.resume_filename if student.profile else None
    if not filename:
        flash("Upload a resume before analyzing it.", "error")
        return redirect(url_for("student.dashboard"))
    resume_path = Path(current_app.config["UPLOAD_FOLDER"]) / filename
    if not resume_path.is_file() or resume_path.name != filename:
        flash("The saved resume file could not be found. Upload it again.", "error")
        return redirect(url_for("student.dashboard"))
    result = _add_resume_skills(student, filename, resume_path.read_bytes())
    db.session.commit()
    category = "info" if result["warning"] else "success"
    flash(_resume_result_message(student, result), category)
    return redirect(url_for("student.dashboard"))


@student_bp.get("/resume")
def resume():
    student = current_student()
    filename = student.profile.resume_filename if student.profile else None
    if not filename:
        abort(404)
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename, as_attachment=True)


@student_bp.get("/skills")
def skills():
    student = current_student()
    links = StudentSkill.query.filter_by(student_id=student.id).order_by(StudentSkill.id).all()
    available = Skill.query.filter(~Skill.student_links.any(StudentSkill.student_id == student.id)).order_by(Skill.name).all()
    return render_template("student/skills.html", links=links, available=available)


@student_bp.post("/skills/add")
def add_skill():
    student = current_student()
    skill = db.session.get(Skill, request.form.get("skill_id", type=int))
    proficiency = request.form.get("proficiency", "Beginner")
    if not skill or proficiency not in {"Beginner", "Intermediate", "Advanced"}:
        flash("Choose a valid skill and proficiency.", "error")
    elif StudentSkill.query.filter_by(student_id=student.id, skill_id=skill.id).first():
        flash("That skill is already in your profile.", "error")
    else:
        db.session.add(StudentSkill(student=student, skill=skill, proficiency=proficiency))
        db.session.commit()
        flash(f"{skill.name} added to your skills.", "success")
    return redirect(url_for("student.skills"))


@student_bp.post("/skills/<int:link_id>/update")
def update_skill(link_id):
    link = _get_student_skill(current_student(), link_id)
    proficiency = request.form.get("proficiency")
    if proficiency not in {"Beginner", "Intermediate", "Advanced"}:
        flash("Choose a valid proficiency.", "error")
    else:
        link.proficiency = proficiency
        db.session.commit()
        flash("Proficiency updated.", "success")
    return redirect(url_for("student.skills"))


@student_bp.post("/skills/<int:link_id>/delete")
def delete_skill(link_id):
    db.session.delete(_get_student_skill(current_student(), link_id))
    db.session.commit()
    flash("Skill removed from your profile.", "success")
    return redirect(url_for("student.skills"))


@student_bp.route("/skill-gap", methods=["GET", "POST"])
def skill_gap():
    student = current_student()
    roles = CareerRole.query.order_by(CareerRole.title).all()
    role_id = request.form.get("role_id", type=int) if request.method == "POST" else request.args.get("role_id", type=int)
    role = db.session.get(CareerRole, role_id) if role_id else (student.profile.career_role if student.profile else None)
    if request.method == "POST" and role:
        if not student.profile:
            student.profile = StudentProfile()
        student.profile.career_role = role
        db.session.commit()
    analysis = analyze_skill_gap(student, role) if role else None
    recommendations_by_skill = recommend_courses(student, analysis["missing"]) if analysis else {}
    comparison_values = []
    if analysis:
        available_names = {skill.name.casefold() for skill in analysis["available"]}
        comparison_values = [1 if skill.name.casefold() in available_names else 0 for skill in analysis["required"]]
    return render_template(
        "student/skill_gap.html", roles=roles, role=role, analysis=analysis,
        recommendations_by_skill=recommendations_by_skill, comparison_values=comparison_values,
    )


@student_bp.get("/courses")
def courses():
    student = current_student()
    progress = {record.course_id: record for record in CourseProgress.query.filter_by(student_id=student.id).all()}
    role = student.profile.career_role if student.profile else None
    missing_ids = []
    if role:
        missing_ids = [skill.id for skill in analyze_skill_gap(student, role)["missing"]]
    catalog = Course.query.order_by(Course.title).all()
    ordered = sorted(catalog, key=lambda course: (course.skill_id not in missing_ids, course.title.casefold()))
    return render_template("student/courses.html", courses=ordered, progress=progress, missing_ids=missing_ids)


@student_bp.post("/courses/<int:course_id>/toggle")
def toggle_course(course_id):
    student = current_student()
    course = db.session.get(Course, course_id)
    if not course:
        abort(404)
    record = CourseProgress.query.filter_by(student_id=student.id, course_id=course.id).first()
    if not record:
        record = CourseProgress(student=student, course=course)
        db.session.add(record)
    record.completed = not record.completed
    record.completed_at = utc_now() if record.completed else None
    db.session.commit()
    flash("Course progress updated.", "success")
    return redirect(url_for("student.courses"))


@student_bp.get("/opportunities")
def opportunities():
    student = current_student()
    names = [link.skill.name for link in student.skills]
    kind = request.args.get("type", "all")
    query = request.args.get("q", "").strip()
    skill_query = request.args.get("skill", "").strip().casefold()
    experience_query = request.args.get("experience", "").strip().casefold()
    jobs = Job.query.filter_by(active=True).order_by(Job.created_at.desc()).all()
    internships = Internship.query.filter_by(active=True).order_by(Internship.created_at.desc()).all()
    if query:
        query_lower = query.casefold()
        jobs = [job for job in jobs if query_lower in f"{job.title} {job.company_name} {job.location}".casefold()]
        internships = [item for item in internships if query_lower in f"{item.title} {item.company_name} {item.location}".casefold()]
    if skill_query:
        jobs = [job for job in jobs if skill_query in " ".join(skill.name for skill in job.skills).casefold()]
        internships = [item for item in internships if skill_query in " ".join(skill.name for skill in item.skills).casefold()]
    if experience_query:
        jobs = [job for job in jobs if experience_query in (job.experience or "").casefold()]
    job_apps = {app.job_id for app in Application.query.filter_by(student_id=student.id).filter(Application.job_id.isnot(None)).all()}
    internship_apps = {app.internship_id for app in Application.query.filter_by(student_id=student.id).filter(Application.internship_id.isnot(None)).all()}
    job_results = sorted(((job, match_percentage(names, job.skills), job.id in job_apps) for job in jobs), key=lambda item: item[1], reverse=True) if kind in {"all", "jobs"} else []
    internship_results = sorted(((item, match_percentage(names, item.skills), item.id in internship_apps) for item in internships), key=lambda item: item[1], reverse=True) if kind in {"all", "internships"} else []
    live_jobs = []
    live_jobs_notice = None
    remotive_jobs = []
    remotive_notice = None
    remotive_internships = []
    remotive_internship_notice = None
    if kind in {"all", "jobs"}:
        try:
            remotive_jobs = search_remotive_jobs(query, skill_query, experience_query)
        except JobProviderError:
            remotive_notice = "Remotive listings are temporarily unavailable. You can still browse the placement-team listings below."
        try:
            live_jobs = search_adzuna_jobs(query, skill_query, experience_query)
        except JobProviderNotConfigured:
            live_jobs_notice = "Live India jobs need Adzuna credentials. Set ADZUNA_APP_ID and ADZUNA_APP_KEY in your local .env file, then restart the app."
        except JobProviderError:
            live_jobs_notice = "Live listings are temporarily unavailable. You can still browse the placement-team listings below."
    if kind in {"all", "internships"}:
        try:
            remotive_internships = search_remotive_jobs(
                query, skill_query, experience_query, internship_only=True
            )
        except JobProviderError:
            remotive_internship_notice = "Remotive internship listings are temporarily unavailable. You can still browse the placement-team listings below."
    return render_template(
        "student/opportunities.html", jobs=job_results, internships=internship_results,
        query=query, kind=kind, skill=skill_query, experience=experience_query,
        live_jobs=live_jobs, live_jobs_notice=live_jobs_notice,
        remotive_jobs=remotive_jobs, remotive_notice=remotive_notice,
        remotive_internships=remotive_internships,
        remotive_internship_notice=remotive_internship_notice,
    )


@student_bp.route("/apply/<string:kind>/<int:opportunity_id>", methods=["GET", "POST"])
def apply(kind, opportunity_id):
    student = current_student()
    if kind == "job":
        opportunity = db.session.get(Job, opportunity_id)
        if not opportunity or not opportunity.active:
            abort(404)
    elif kind == "internship":
        opportunity = db.session.get(Internship, opportunity_id)
        if not opportunity or not opportunity.active:
            abort(404)
    else:
        abort(404)
    if opportunity.title.startswith("DEMO:") or "DEMO ONLY" in (opportunity.eligibility or ""):
        flash("Demo listings are fictional and cannot be applied to.", "error")
        return redirect(url_for("student.opportunities"))

    application_query = Application.query.filter_by(student_id=student.id)
    if kind == "job":
        application_query = application_query.filter_by(job_id=opportunity_id)
    else:
        application_query = application_query.filter_by(internship_id=opportunity_id)
    existing = application_query.first()
    if existing:
        flash("You have already applied to this opportunity.", "error")
        return redirect(url_for("student.applications"))

    form_data = {
        "applicant_name": request.form.get("applicant_name", student.full_name).strip(),
        "applicant_email": request.form.get("applicant_email", student.email).strip().lower(),
        "applicant_mobile": request.form.get("applicant_mobile", student.mobile).strip(),
        "cover_letter": request.form.get("cover_letter", "").strip(),
    }
    if request.method == "GET":
        return render_template(
            "student/apply.html", kind=kind, opportunity=opportunity,
            student=student, form_data=form_data,
        )

    if not all(form_data[key] for key in ("applicant_name", "applicant_email", "applicant_mobile")):
        flash("Please complete your name, email, and phone number.", "error")
    elif "@" not in form_data["applicant_email"] or "." not in form_data["applicant_email"].split("@")[-1]:
        flash("Enter a valid email address.", "error")
    elif len(form_data["applicant_name"]) > 120 or len(form_data["applicant_email"]) > 120:
        flash("Name and email must be 120 characters or fewer.", "error")
    elif len(form_data["applicant_mobile"]) > 20 or len(form_data["cover_letter"]) > 4000:
        flash("Phone must be 20 characters or fewer and cover letter 4,000 characters or fewer.", "error")
    else:
        application = Application(
            student_id=student.id,
            job_id=opportunity.id if kind == "job" else None,
            internship_id=opportunity.id if kind == "internship" else None,
            **form_data,
        )
        db.session.add(application)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("You have already applied to this opportunity.", "error")
            return redirect(url_for("student.applications"))
        flash("Your application was submitted. You can follow updates here.", "success")
        return redirect(url_for("student.applications"))

    return render_template(
        "student/apply.html", kind=kind, opportunity=opportunity,
        student=student, form_data=form_data,
    )


@student_bp.get("/applications")
def applications():
    records = Application.query.filter_by(student_id=current_student().id).order_by(Application.applied_at.desc()).all()
    return render_template("student/applications.html", applications=records, statuses=APPLICATION_STATUSES)

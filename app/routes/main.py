from flask import Blueprint, render_template, request
from sqlalchemy import or_

from app.models import Internship, Job

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def index():
    return render_template("main/index.html")


@main_bp.get("/opportunities")
def opportunities():
    query = request.args.get("q", "").strip()
    kind = request.args.get("type", "all")
    skill_query = request.args.get("skill", "").strip().casefold()
    experience_query = request.args.get("experience", "").strip().casefold()
    jobs = Job.query.filter_by(active=True)
    internships = Internship.query.filter_by(active=True)
    if query:
        pattern = f"%{query}%"
        jobs = jobs.filter(or_(Job.title.ilike(pattern), Job.company_name.ilike(pattern), Job.location.ilike(pattern)))
        internships = internships.filter(or_(Internship.title.ilike(pattern), Internship.company_name.ilike(pattern), Internship.location.ilike(pattern)))
    job_records = jobs.order_by(Job.created_at.desc()).all() if kind in {"all", "jobs"} else []
    internship_records = internships.order_by(Internship.created_at.desc()).all() if kind in {"all", "internships"} else []
    if skill_query:
        job_records = [job for job in job_records if skill_query in " ".join(skill.name for skill in job.skills).casefold()]
        internship_records = [item for item in internship_records if skill_query in " ".join(skill.name for skill in item.skills).casefold()]
    if experience_query:
        job_records = [job for job in job_records if experience_query in (job.experience or "").casefold()]
    return render_template(
        "main/opportunities.html",
        jobs=job_records, internships=internship_records, query=query, kind=kind,
        skill=skill_query, experience=experience_query,
    )

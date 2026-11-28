import time

from flask import Blueprint, current_app, jsonify, render_template, request, session
from sqlalchemy import or_

from app.models import Internship, Job
from app.services.career_chatbot import ChatbotNotConfigured, ChatbotServiceError, generate_project_reply
from app.services.job_sources import JobProviderError, JobProviderNotConfigured, search_adzuna_jobs, search_remotive_jobs

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def index():
    return render_template("main/index.html")


@main_bp.get("/assistant")
def project_assistant():
    return render_template(
        "main/assistant.html",
        assistant_ai_enabled=bool(current_app.config.get("OPENAI_API_KEY", "").strip()),
    )


@main_bp.post("/assistant/chat")
def project_assistant_message():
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

    now = int(time.time())
    recent = [stamp for stamp in session.get("project_guide_chat_times", []) if now - stamp < 3600]
    if len(recent) >= 20:
        return jsonify(error="Chat limit reached for this hour. Please try again later."), 429
    if recent and now - recent[-1] < 2:
        return jsonify(error="Please wait a moment before sending another message."), 429
    recent.append(now)
    session["project_guide_chat_times"] = recent

    try:
        reply = generate_project_reply(safe_history, message.strip())
    except ChatbotNotConfigured:
        return jsonify(error="The project guide is not configured yet."), 503
    except ChatbotServiceError:
        current_app.logger.warning("Project guide could not generate a reply.")
        return jsonify(error="The project guide could not respond right now. Please try again shortly."), 502
    return jsonify(reply=reply)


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
        "main/opportunities.html",
        jobs=job_records, internships=internship_records, query=query, kind=kind,
        skill=skill_query, experience=experience_query,
        live_jobs=live_jobs, live_jobs_notice=live_jobs_notice,
        remotive_jobs=remotive_jobs, remotive_notice=remotive_notice,
        remotive_internships=remotive_internships,
        remotive_internship_notice=remotive_internship_notice,
    )

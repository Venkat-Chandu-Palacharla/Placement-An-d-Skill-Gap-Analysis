# Source Audit Report

## Existing strengths
- Flask application factory and blueprint architecture are preserved.
- Student and admin authentication use separate roles and Werkzeug password hashes.
- SQLAlchemy models include student profiles, skills, roles, courses, jobs, internships, applications, and course progress.
- Skill-gap readiness, course recommendations, opportunity matching, application statuses, and Pandas/Chart.js reports are implemented.
- CSRF protection is enabled for protected forms and profile, catalog, application, and status updates.

## Resolved findings
- Production startup now requires MySQL via `mysql+pymysql` and no longer silently defaults to SQLite.
- Resume uploads now validate PDF, DOC, and DOCX signatures and require private storage.
- Admin users can download a student's stored resume through an admin-only route.
- Profile management now stores CGPA and percentage.
- Invalid job or internship application IDs now return 404 instead of crashing.
- Job and internship searches support text, required-skill, and experience filters.
- Login attempts now have a short in-memory lockout after repeated failures.
- Student and admin sessions receive a finite lifetime.

## Remaining operational requirements
- Configure a real MySQL server and least-privilege database account.
- Replace sample opportunity URLs and catalog entries with approved college data.
- The current login lockout is process-local; use Redis or a database-backed throttle for multiple application workers.
- Forgot-password delivery requires an SMTP/provider integration and is not included without email configuration.

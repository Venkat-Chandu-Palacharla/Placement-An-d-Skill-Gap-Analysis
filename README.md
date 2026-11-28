# Smart Placement & Internship Portal

Pathway is a Flask application for student career preparation and placement operations. It includes student and admin accounts, a MySQL-compatible SQLAlchemy schema, skill-gap analysis, course progress, opportunity matching, application tracking, and placement reports.

## Project Structure

```text
app/
  models/       SQLAlchemy entities and relationships
  routes/       Public, authentication, student, and admin blueprints
  services/     Skill-gap and opportunity matching logic
  templates/    Responsive Bootstrap screens
  static/       CSS and Chart.js setup
  seed.py       Starter role, skill, course, and sample opportunity catalog
instance/       Private resume uploads (generated)
database/       MySQL database setup script
tests/          Isolated workflow tests
run.py          Flask application entry point
```

## Setup

1. Install Python 3.11 or newer.
2. Create and activate a virtual environment, then install dependencies:

   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env`. For a local demonstration, use SQLite and set `ALLOW_LOCAL_SQLITE=1`. For production, use MySQL and set `ALLOW_LOCAL_SQLITE=0`.
4. Create the tables and starter catalog, then start the server:

   ```powershell
   flask --app run.py init-db
   python run.py
   ```

   Re-running `flask --app run.py init-db` also applies SQLite-only column migrations for existing local databases.

5. Open `http://127.0.0.1:5000`. Register a student from the home page. Create an admin from the terminal:

   ```powershell
   flask --app run.py create-admin
   ```

   Then sign in at `/auth/admin-login`.

The starter catalog includes sample job and internship records to make a local demonstration usable. Replace these with verified opportunities from the admin dashboard before presenting the portal as a live listings service.

## MySQL Configuration

Create a database named `smart_placement_db` in MySQL, then set `DATABASE_URL` in `.env`:

```text
DATABASE_URL=mysql+pymysql://placement_user:your_password@localhost/smart_placement_db?charset=utf8mb4
```

Use a database user with only the permissions the app needs. The `init-db` command creates the ORM tables and starter catalog in whichever database URL is configured. Do not commit `.env` or real student/resume data.

## Database Relationships

- `students` has one `student_profiles` record and many `student_skills`, `applications`, and `course_progress` records.
- `skills` is shared by students, career roles, jobs, internships, and courses. `role_skills`, `job_skills`, and `internship_skills` hold the many-to-many requirements.
- `applications` references one student and exactly one job or internship. Unique constraints prevent duplicate applications to the same opportunity.
- `admins` is separate from students; session role checks protect student and admin blueprints.

## Included Workflows

1. **Foundation and database:** app factory, strict environment configuration, MySQL via PyMySQL, table initialization, and seed catalog.
2. **Authentication:** student registration/login, separately provisioned admin accounts, password hashing, session roles, CSRF-protected POST forms, and route authorization.
3. **Student preparation:** editable profile and private resume download, skill inventory, selected career goal, database-based readiness percentage, and missing-skill course recommendations.
   Students can upload PDF, DOC, or DOCX resumes from the dashboard to detect skills already in the catalog. PDFs need selectable text; image-only scanned PDFs are not parsed automatically.
4. **Opportunities:** searchable jobs and internships, skill-overlap match ranking, application submission, duplicate prevention, and student application history.
5. **Admin operations:** student directory, create/edit/delete management for skills, roles, courses, jobs, and internships, plus application status review.
6. **Reports:** Pandas aggregation rendered with Chart.js for student skills, career readiness, application status, and opportunity type.
7. **Verification:** workflow tests use an isolated in-memory SQLite database.

## Tests

```powershell
python -m unittest discover -s tests -v
```

## Security and Deployment Notes

- Passwords are stored as Werkzeug password hashes; do not use a shared demo admin password.
- Resume uploads accept PDF/DOC/DOCX extensions, are limited to 5 MB by default, stored outside `static`, and served only through the authenticated student's own route.
- Set a strong `SECRET_KEY`, use HTTPS, use a least-privilege MySQL account, and run behind a production WSGI server (for example Waitress on Windows or Gunicorn on Linux). Keep Flask debug mode off in production.
- The current starter does not send email or scrape external job boards. Application status updates are managed inside the portal; external application links are optional metadata.

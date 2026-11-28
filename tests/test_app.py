import unittest
from io import BytesIO
import json
from types import SimpleNamespace
from unittest.mock import patch

from docx import Document
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from app import create_app
from app.extensions import db
from app.models import Admin, Application, CareerRole, Course, Internship, Job, Skill, Student, StudentSkill
from app.seed import seed_database
from app.services.job_sources import JobProviderNotConfigured, search_adzuna_jobs, search_remotive_jobs
from app.services.resume_skills import find_resume_skills


class PortalWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "WTF_CSRF_ENABLED": False,
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "SECRET_KEY": "test-secret",
            "OPENAI_API_KEY": "",
            "ADZUNA_APP_ID": "",
            "ADZUNA_APP_KEY": "",
            "ADZUNA_COUNTRY": "in",
        })
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        seed_database()
        self.client = self.app.test_client()
        remotive_main_patch = patch("app.routes.main.search_remotive_jobs", return_value=[])
        remotive_student_patch = patch("app.routes.student.search_remotive_jobs", return_value=[])
        remotive_main_patch.start()
        remotive_student_patch.start()
        self.addCleanup(remotive_main_patch.stop)
        self.addCleanup(remotive_student_patch.stop)

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def register_student(self):
        return self.client.post("/auth/register", data={
            "full_name": "Taylor Student",
            "username": "taylor",
            "email": "taylor@example.edu",
            "mobile": "5551234567",
            "password": "strong-pass-123",
            "college_name": "North College",
            "degree": "B.Tech",
            "department": "Computer Science",
            "graduation_year": "2027",
        }, follow_redirects=True)

    def test_student_registration_and_protected_dashboard(self):
        self.assertEqual(self.client.get("/student/").status_code, 302)
        response = self.register_student()
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Taylor", response.data)
        self.assertEqual(Student.query.count(), 1)

    def test_seeded_india_jobs_are_labeled_demo_and_seed_is_idempotent(self):
        demo_jobs = Job.query.filter(Job.title.like("DEMO:%")).order_by(Job.title).all()
        self.assertEqual(len(demo_jobs), 4)
        for job in demo_jobs:
            with self.subTest(title=job.title):
                self.assertIn(", India", job.location)
                self.assertIn("DEMO ONLY", job.description)
                self.assertIn("(demo)", job.salary.casefold())
                self.assertEqual(job.application_url, "")

        job_count = Job.query.count()
        seed_database()
        self.assertEqual(Job.query.count(), job_count)

    def test_seeded_internship_is_demo_and_cannot_be_applied_to(self):
        internship = Internship.query.filter(Internship.title.like("DEMO:%")).one()
        self.assertIn("DEMO ONLY", internship.description)
        self.assertEqual(internship.application_url, "")

    def test_redesigned_student_and_admin_pages_render(self):
        self.register_student()
        for path in [
            "/student/",
            "/student/skills",
            "/student/skill-gap",
            "/student/opportunities",
            "/student/applications",
        ]:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

        with self.client.session_transaction() as browser_session:
            browser_session.update(role="admin", user_id=1, user_name="Placement Admin")
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        self.assertEqual(self.client.get("/auth/login").status_code, 200)
        self.assertEqual(self.client.get("/auth/register").status_code, 200)
        self.assertEqual(self.client.get("/opportunities").status_code, 200)

    def test_external_job_search_requires_provider_credentials(self):
        response = self.client.get("/opportunities")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Live India jobs need Adzuna credentials", response.data)
        self.assertNotIn(b"Back to all opportunities", response.data)
        with self.app.app_context():
            with self.assertRaises(JobProviderNotConfigured):
                search_adzuna_jobs("Python")

    def test_remotive_public_feed_needs_no_key_is_cached_and_is_attributed(self):
        payload = {
            "jobs": [{
                "id": 123,
                "title": "Python Developer",
                "company_name": "Remote Example",
                "candidate_required_location": "Worldwide",
                "description": "<p>Build services with <strong>Python</strong>.</p>",
                "salary": "$80,000 - $100,000",
                "job_type": "full_time",
                "publication_date": "2025-01-01",
                "url": "https://remotive.com/remote-jobs/software-dev/python-developer-123",
            }, {
                "id": 124,
                "title": "Content Writing Intern",
                "company_name": "Remote Internship Example",
                "candidate_required_location": "Worldwide",
                "description": "<p>Create short content for the product blog.</p>",
                "salary": "",
                "job_type": "internship",
                "publication_date": "2025-01-02",
                "url": "https://remotive.com/remote-jobs/marketing/content-writing-intern-124",
            }]
        }
        response_body = BytesIO(json.dumps(payload).encode("utf-8"))
        with self.app.app_context():
            with patch("app.services.job_sources.urlopen", return_value=response_body) as urlopen:
                results = search_remotive_jobs("Python")
                cached_results = search_remotive_jobs("Developer")
                internship_results = search_remotive_jobs(internship_only=True)
        self.assertEqual(len(urlopen.call_args_list), 1)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["company"], "Remote Example")
        self.assertEqual(results[0]["location"], "Worldwide")
        self.assertEqual(results[0]["description"], "Build services with Python.")
        self.assertEqual(results[0]["source"], "Remotive")
        self.assertEqual(cached_results[0]["title"], "Python Developer")
        self.assertEqual([item["title"] for item in internship_results], ["Content Writing Intern"])
        self.assertEqual(urlopen.call_args.args[0].full_url, "https://remotive.com/api/remote-jobs")

        with patch("app.routes.main.search_remotive_jobs", return_value=results):
            public_response = self.client.get("/opportunities?type=jobs")
        self.assertEqual(public_response.status_code, 200)
        self.assertIn(b"Python Developer", public_response.data)
        self.assertIn(b"View on Remotive", public_response.data)
        self.assertIn(b"supplied by", public_response.data)
        self.assertIn(b' href="/opportunities"', public_response.data)
        self.assertIn(b"Back to all opportunities", public_response.data)

        with patch("app.routes.main.search_remotive_jobs", return_value=internship_results):
            public_internships = self.client.get("/opportunities?type=internships")
        self.assertEqual(public_internships.status_code, 200)
        self.assertIn(b"Content Writing Intern", public_internships.data)
        self.assertIn(b"Remote internships from Remotive", public_internships.data)

        self.register_student()
        with patch("app.routes.student.search_remotive_jobs", return_value=results):
            student_response = self.client.get("/student/opportunities?type=jobs")
        self.assertEqual(student_response.status_code, 200)
        self.assertIn(b"not skill-matched or tracked", student_response.data)
        self.assertIn(b"Python Developer", student_response.data)
        self.assertIn(b' href="/student/opportunities"', student_response.data)
        self.assertIn(b"Back to all opportunities", student_response.data)

        with patch("app.routes.student.search_remotive_jobs", return_value=internship_results):
            student_internships = self.client.get("/student/opportunities?type=internships")
        self.assertEqual(student_internships.status_code, 200)
        self.assertIn(b"Content Writing Intern", student_internships.data)

    def test_adzuna_results_are_normalized_and_shown_alongside_curated_jobs(self):
        self.app.config.update(ADZUNA_APP_ID="test-app-id", ADZUNA_APP_KEY="test-app-key")
        payload = {
            "results": [{
                "id": "external-123",
                "title": "**Python** Developer",
                "company": {"display_name": "Example Co"},
                "location": {"display_name": "Hyderabad"},
                "description": "Build APIs with Python.",
                "salary_min": 50000,
                "salary_max": 70000,
                "redirect_url": "https://jobs.example.test/apply",
            }]
        }
        response_body = BytesIO(json.dumps(payload).encode("utf-8"))
        with self.app.app_context():
            with patch("app.services.job_sources.urlopen", return_value=response_body) as urlopen:
                results = search_adzuna_jobs("Python", "SQL", limit=3)
        self.assertEqual(results[0]["title"], "Python Developer")
        self.assertEqual(results[0]["salary_range"], "50,000–70,000")
        self.assertEqual(results[0]["url"], "https://jobs.example.test/apply")
        request_url = urlopen.call_args.args[0].full_url
        self.assertIn("/jobs/in/search/1?", request_url)
        self.assertIn("results_per_page=3", request_url)

        with patch("app.routes.main.search_adzuna_jobs", return_value=results):
            public_response = self.client.get("/opportunities?type=jobs")
        self.assertEqual(public_response.status_code, 200)
        self.assertIn(b"Current Indian job opportunities", public_response.data)
        self.assertIn(b"Python Developer", public_response.data)
        self.assertIn(b"View &amp; apply on Adzuna", public_response.data)

        self.register_student()
        with patch("app.routes.student.search_adzuna_jobs", return_value=results):
            student_response = self.client.get("/student/opportunities?type=jobs")
        self.assertEqual(student_response.status_code, 200)
        self.assertIn(b"Current Indian job opportunities", student_response.data)
        self.assertIn(b"External jobs are not scored", student_response.data)
        self.assertIn(b"Python Developer", student_response.data)
        self.assertIn(b"View &amp; apply on Adzuna", student_response.data)

    def test_skill_gap_uses_saved_database_skills(self):
        self.register_student()
        student = Student.query.first()
        python = Skill.query.filter_by(name="Python").first()
        student.skills.append(StudentSkill(skill=python, proficiency="Intermediate"))
        role = CareerRole.query.filter_by(title="Python Developer").first()
        response = self.client.post("/student/skill-gap", data={"role_id": role.id}, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Python", response.data)
        self.assertIn(b"Readiness score", response.data)
        self.assertIn(b"What to learn for Python Developer", response.data)
        self.assertIn(b"Learn SQL", response.data)
        sql_course = Course.query.filter_by(title="SQL for Data Work").first()
        self.assertIsNotNone(sql_course)
        self.client.post(f"/student/courses/{sql_course.id}/toggle")
        response = self.client.get("/student/skill-gap")
        self.assertNotIn(b"SQL for Data Work", response.data)

    def test_duplicate_job_applications_are_prevented(self):
        self.register_student()
        job = Job(
            company_name="Test Employer",
            title="Junior Developer",
            description="Test role",
            location="Bengaluru, India",
        )
        db.session.add(job)
        db.session.commit()
        application_data = {
            "applicant_name": "Taylor Student",
            "applicant_email": "taylor@example.edu",
            "applicant_mobile": "5551234567",
            "cover_letter": "I am interested in this role.",
        }
        for _ in range(2):
            response = self.client.post(
                f"/student/apply/job/{job.id}",
                data=application_data,
                follow_redirects=True,
            )
            self.assertEqual(response.status_code, 200)
        self.assertEqual(Application.query.count(), 1)

    def test_job_application_form_saves_contact_details_and_cover_letter(self):
        self.register_student()
        job = Job(
            company_name="Test Employer",
            title="Junior Developer",
            description="Build useful software.",
            location="Bengaluru, India",
        )
        db.session.add(job)
        db.session.commit()

        public_response = self.client.get("/opportunities?type=jobs")
        self.assertIn(
            f'href="/student/apply/job/{job.id}"'.encode(),
            public_response.data,
        )
        student_response = self.client.get("/student/opportunities?type=jobs")
        self.assertIn(
            f'href="/student/apply/job/{job.id}"'.encode(),
            student_response.data,
        )
        form_response = self.client.get(f"/student/apply/job/{job.id}")
        self.assertEqual(form_response.status_code, 200)
        self.assertIn(b"Apply for Junior Developer", form_response.data)
        self.assertIn(b"value=\"taylor@example.edu\"", form_response.data)

        invalid_response = self.client.post(
            f"/student/apply/job/{job.id}",
            data={
                "applicant_name": "Taylor Student",
                "applicant_email": "not-an-email",
                "applicant_mobile": "5551234567",
            },
        )
        self.assertEqual(invalid_response.status_code, 200)
        self.assertIn(b"Enter a valid email address.", invalid_response.data)
        self.assertEqual(Application.query.count(), 0)

        submitted_response = self.client.post(
            f"/student/apply/job/{job.id}",
            data={
                "applicant_name": "Taylor Student",
                "applicant_email": "taylor@example.edu",
                "applicant_mobile": "5551234567",
                "cover_letter": "I would love to join the team.",
            },
            follow_redirects=True,
        )
        self.assertEqual(submitted_response.status_code, 200)
        application = Application.query.one()
        self.assertEqual(application.applicant_name, "Taylor Student")
        self.assertEqual(application.applicant_email, "taylor@example.edu")
        self.assertEqual(application.applicant_mobile, "5551234567")
        self.assertEqual(application.cover_letter, "I would love to join the team.")

        with self.client.session_transaction() as browser_session:
            browser_session.update(role="admin", user_id=1, user_name="Placement Admin")
        admin_response = self.client.get("/admin/applications")
        self.assertIn(b"View cover letter", admin_response.data)
        self.assertIn(b"I would love to join the team.", admin_response.data)
        self.assertIn(b"5551234567", admin_response.data)

    def test_guest_can_register_and_return_to_application_form(self):
        job = Job(
            company_name="Test Employer",
            title="Junior Developer",
            description="Build useful software.",
            location="Bengaluru, India",
        )
        db.session.add(job)
        db.session.commit()
        application_path = f"/student/apply/job/{job.id}"

        response = self.client.get(application_path)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth/login?next=", response.location)

        login_page = self.client.get(response.location)
        self.assertIn(
            f"/auth/register?next={application_path}".encode(),
            login_page.data,
        )
        registration_response = self.client.post(
            f"/auth/register?next={application_path}",
            data={
                "full_name": "Taylor Student",
                "username": "taylor",
                "email": "taylor@example.edu",
                "mobile": "5551234567",
                "password": "strong-pass-123",
                "college_name": "North College",
                "degree": "B.Tech",
                "department": "Computer Science",
                "graduation_year": "2027",
            },
            follow_redirects=True,
        )
        self.assertEqual(registration_response.status_code, 200)
        self.assertIn(b"Apply for Junior Developer", registration_response.data)

    def test_demo_india_job_cannot_be_applied_to(self):
        self.register_student()
        demo_job = Job.query.filter(Job.title.like("DEMO:%")).first()
        response = self.client.post(
            f"/student/apply/job/{demo_job.id}", follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Demo listings are fictional and cannot be applied to.", response.data)
        self.assertEqual(Application.query.count(), 0)
        demo_internship = Internship.query.filter(Internship.title.like("DEMO:%")).first()
        response = self.client.post(
            f"/student/apply/internship/{demo_internship.id}", follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Demo listings are fictional and cannot be applied to.", response.data)
        self.assertEqual(Application.query.count(), 0)

    def test_invalid_application_and_resume_are_rejected(self):
        self.register_student()
        response = self.client.post("/student/apply/job/999999", follow_redirects=True)
        self.assertEqual(response.status_code, 404)
        response = self.client.post(
            "/student/profile",
            data={
                "full_name": "Taylor Student",
                "username": "taylor",
                "mobile": "5551234567",
                "college_name": "North College",
                "degree": "B.Tech",
                "department": "Computer Science",
                "graduation_year": "2027",
                "cgpa": "8.25",
                "percentage": "82.5",
                "resume": (BytesIO(b"not-a-real-pdf"), "resume.pdf"),
            },
            content_type="multipart/form-data",
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"invalid or corrupted", response.data)

    def test_dashboard_resume_upload_adds_detected_docx_skills(self):
        self.register_student()
        student = Student.query.first()
        student.profile.career_role = CareerRole.query.filter_by(title="Python Developer").first()
        db.session.commit()
        document = Document()
        for line in [
            "Taylor Student",
            "taylor@example.edu | 5551234567",
            "Summary",
            "Junior developer interested in backend engineering.",
            "Education",
            "B.Tech Computer Science",
            "North College",
            "Graduation year: 2027",
            "CGPA: 8.5",
            "Experience with Python, SQL, and JavaScript.",
            "Projects",
            "Placement portal built with Python and SQL.",
            "Certifications",
            "Cloud foundations certificate",
        ]:
            document.add_paragraph(line)
        content = BytesIO()
        document.save(content)
        content.seek(0)
        response = self.client.post(
            "/student/resume/upload",
            data={"resume": (content, "candidate.docx")},
            content_type="multipart/form-data",
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Added 3 skills", response.data)
        self.assertIn(b"Filled profile fields: Summary, Projects, Certifications, CGPA", response.data)
        self.assertIn(b"Skill-gap readiness for Python Developer is now 33%", response.data)
        self.assertEqual(StudentSkill.query.count(), 3)
        student = Student.query.first()
        self.assertAlmostEqual(float(student.profile.cgpa), 8.5)
        self.assertIn("backend engineering", student.profile.bio)
        self.assertIn("Placement portal", student.profile.projects)
        self.assertIn("Cloud foundations", student.profile.certifications)

    def test_resume_skill_extraction_reads_pdf_text(self):
        writer = PdfWriter()
        page = writer.add_blank_page(width=612, height=792)
        font = writer._add_object(DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }))
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font}),
        })
        stream = DecodedStreamObject()
        stream.set_data(b"BT /F1 12 Tf 72 720 Td (Python and SQL) Tj ET")
        page[NameObject("/Contents")] = writer._add_object(stream)
        content = BytesIO()
        writer.write(content)
        found = find_resume_skills("candidate.pdf", content.getvalue(), Skill.query.all())
        self.assertEqual({skill.name for skill in found}, {"Python", "SQL"})

    def test_student_career_chat_uses_saved_profile_context(self):
        self.register_student()
        self.app.config["OPENAI_API_KEY"] = "test-api-key"
        self.assertEqual(self.client.get("/student/chat").status_code, 200)
        with patch("app.routes.student.generate_reply", return_value="Start with SQL and Flask.") as generate:
            response = self.client.post("/student/chat", json={"message": "What should I learn next?", "history": []})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["reply"], "Start with SQL and Flask.")
        self.assertEqual(generate.call_args.args[0].email, "taylor@example.edu")

    def test_student_career_chat_requires_server_api_key(self):
        self.register_student()
        response = self.client.post("/student/chat", json={"message": "Help me plan my learning."})
        self.assertEqual(response.status_code, 503)
        self.assertIn("OPENAI_API_KEY", response.json["error"])

    def test_public_project_guide_answers_account_and_project_questions_without_ai(self):
        response = self.client.get("/assistant")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Create account", response.data)
        self.assertIn(b"How can I help with Pathway?", response.data)
        self.assertIn(b"Project help is ready", response.data)

        response = self.client.post("/assistant/chat", json={"message": "How do I create an account?"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("/auth/register", response.json["reply"])
        with self.client.session_transaction() as session:
            session.pop("project_guide_chat_times", None)
        response = self.client.post("/assistant/chat", json={"message": "What is this project used for?"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("placement and career-preparation portal", response.json["reply"])

    def test_project_assistant_shows_ai_mode_without_exposing_api_key(self):
        self.app.config["OPENAI_API_KEY"] = "test-only-api-key"
        response = self.client.get("/assistant")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"AI powered", response.data)
        self.assertNotIn(b"test-only-api-key", response.data)

    def test_legacy_doc_skill_extraction_uses_doc_parser(self):
        with patch(
            "app.services.resume_skills.extract_doc_text",
            return_value=SimpleNamespace(text="Python and SQL"),
        ):
            found = find_resume_skills("candidate.doc", b"legacy document bytes", Skill.query.all())
        self.assertEqual({skill.name for skill in found}, {"Python", "SQL"})

    def test_admin_can_change_application_status(self):
        self.register_student()
        student = Student.query.first()
        job = Job.query.first()
        db.session.add(Application(student=student, job=job))
        admin = Admin(name="Placement Admin", email="admin@example.edu")
        admin.set_password("admin-pass-123")
        db.session.add(admin)
        db.session.commit()
        self.client.post("/auth/logout")
        self.client.post("/auth/admin-login", data={"email": admin.email, "password": "admin-pass-123"})
        application = Application.query.first()
        response = self.client.post(f"/admin/applications/{application.id}/status", data={"status": "Shortlisted"}, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(application.status, "Shortlisted")

    def test_admin_catalog_crud_and_reports(self):
        admin = Admin(name="Placement Admin", email="admin@example.edu")
        admin.set_password("admin-pass-123")
        db.session.add(admin)
        db.session.commit()
        self.client.post("/auth/admin-login", data={"email": admin.email, "password": "admin-pass-123"})
        python = Skill.query.filter_by(name="Python").first()
        response = self.client.post("/admin/manage/roles", data={
            "title": "QA Engineer", "description": "Quality engineering role", "skill_ids": [str(python.id)],
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        role = CareerRole.query.filter_by(title="QA Engineer").first()
        self.assertIsNotNone(role)
        response = self.client.post(f"/admin/manage/roles/{role.id}/edit", data={
            "title": "Test Engineer", "description": "Updated role", "skill_ids": [str(python.id)],
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(CareerRole.query.filter_by(title="Test Engineer").first())
        self.assertEqual(self.client.get("/admin/reports").status_code, 200)
        self.client.post(f"/admin/manage/roles/{role.id}/delete")
        self.assertIsNone(CareerRole.query.filter_by(title="Test Engineer").first())


if __name__ == "__main__":
    unittest.main()

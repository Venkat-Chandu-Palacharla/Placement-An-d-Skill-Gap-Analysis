import unittest
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

from docx import Document
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from app import create_app
from app.extensions import db
from app.models import Admin, Application, CareerRole, Course, Job, Skill, Student, StudentSkill
from app.seed import seed_database
from app.services.resume_skills import find_resume_skills


class PortalWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "WTF_CSRF_ENABLED": False,
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "SECRET_KEY": "test-secret",
        })
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        seed_database()
        self.client = self.app.test_client()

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
        job = Job.query.first()
        for _ in range(2):
            response = self.client.post(f"/student/apply/job/{job.id}", follow_redirects=True)
            self.assertEqual(response.status_code, 200)
        self.assertEqual(Application.query.count(), 1)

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

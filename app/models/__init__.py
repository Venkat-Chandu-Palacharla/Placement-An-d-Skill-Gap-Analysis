from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


role_skills = db.Table(
    "role_skills",
    db.Column("role_id", db.Integer, db.ForeignKey("career_roles.id", ondelete="CASCADE"), primary_key=True),
    db.Column("skill_id", db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True),
)
job_skills = db.Table(
    "job_skills",
    db.Column("job_id", db.Integer, db.ForeignKey("jobs.id", ondelete="CASCADE"), primary_key=True),
    db.Column("skill_id", db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True),
)
internship_skills = db.Table(
    "internship_skills",
    db.Column("internship_id", db.Integer, db.ForeignKey("internships.id", ondelete="CASCADE"), primary_key=True),
    db.Column("skill_id", db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True),
)


class Student(db.Model):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    username = db.Column(db.String(40), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    mobile = db.Column(db.String(20), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    college_name = db.Column(db.String(160), nullable=False)
    degree = db.Column(db.String(80), nullable=False)
    department = db.Column(db.String(100), nullable=False)
    graduation_year = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    profile = db.relationship("StudentProfile", back_populates="student", uselist=False, cascade="all, delete-orphan")
    skills = db.relationship("StudentSkill", back_populates="student", cascade="all, delete-orphan")
    applications = db.relationship("Application", back_populates="student", cascade="all, delete-orphan")
    course_progress = db.relationship("CourseProgress", back_populates="student", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Admin(db.Model):
    __tablename__ = "admins"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class StudentProfile(db.Model):
    __tablename__ = "student_profiles"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), unique=True, nullable=False)
    career_role_id = db.Column(db.Integer, db.ForeignKey("career_roles.id", ondelete="SET NULL"))
    bio = db.Column(db.Text, default="")
    projects = db.Column(db.Text, default="")
    certifications = db.Column(db.Text, default="")
    cgpa = db.Column(db.Numeric(3, 2))
    percentage = db.Column(db.Numeric(5, 2))
    resume_filename = db.Column(db.String(255))
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)

    student = db.relationship("Student", back_populates="profile")
    career_role = db.relationship("CareerRole")


class Skill(db.Model):
    __tablename__ = "skills"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False, index=True)
    category = db.Column(db.String(80), default="Technical", nullable=False)
    student_links = db.relationship("StudentSkill", back_populates="skill", cascade="all, delete-orphan")
    roles = db.relationship("CareerRole", secondary=role_skills, back_populates="skills")
    jobs = db.relationship("Job", secondary=job_skills, back_populates="skills")
    internships = db.relationship("Internship", secondary=internship_skills, back_populates="skills")


class StudentSkill(db.Model):
    __tablename__ = "student_skills"
    __table_args__ = (db.UniqueConstraint("student_id", "skill_id", name="uq_student_skill"),)

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False)
    proficiency = db.Column(db.String(20), nullable=False, default="Beginner")
    student = db.relationship("Student", back_populates="skills")
    skill = db.relationship("Skill", back_populates="student_links")


class CareerRole(db.Model):
    __tablename__ = "career_roles"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), unique=True, nullable=False)
    description = db.Column(db.Text, default="")
    skills = db.relationship("Skill", secondary=role_skills, back_populates="roles", lazy="selectin")


class Course(db.Model):
    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="SET NULL"))
    description = db.Column(db.Text, default="")
    level = db.Column(db.String(30), default="Beginner", nullable=False)
    url = db.Column(db.String(500), nullable=False)
    skill = db.relationship("Skill")
    progress_records = db.relationship("CourseProgress", back_populates="course", cascade="all, delete-orphan")


class Job(db.Model):
    __tablename__ = "jobs"

    id = db.Column(db.Integer, primary_key=True)
    company_name = db.Column(db.String(140), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False)
    location = db.Column(db.String(120), nullable=False)
    salary = db.Column(db.String(80), default="Not disclosed")
    eligibility = db.Column(db.String(255), default="")
    experience = db.Column(db.String(100), default="Fresher")
    deadline = db.Column(db.Date)
    application_url = db.Column(db.String(500), default="")
    active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    skills = db.relationship("Skill", secondary=job_skills, back_populates="jobs", lazy="selectin")
    applications = db.relationship("Application", back_populates="job", cascade="all, delete-orphan")


class Internship(db.Model):
    __tablename__ = "internships"

    id = db.Column(db.Integer, primary_key=True)
    company_name = db.Column(db.String(140), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False)
    duration = db.Column(db.String(80), nullable=False)
    stipend = db.Column(db.String(80), default="Unpaid")
    location = db.Column(db.String(120), nullable=False)
    eligibility = db.Column(db.String(255), default="")
    deadline = db.Column(db.Date)
    application_url = db.Column(db.String(500), default="")
    active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    skills = db.relationship("Skill", secondary=internship_skills, back_populates="internships", lazy="selectin")
    applications = db.relationship("Application", back_populates="internship", cascade="all, delete-orphan")


class Application(db.Model):
    __tablename__ = "applications"
    __table_args__ = (
        db.CheckConstraint("(job_id IS NOT NULL AND internship_id IS NULL) OR (job_id IS NULL AND internship_id IS NOT NULL)", name="ck_application_one_opportunity"),
        db.UniqueConstraint("student_id", "job_id", name="uq_student_job_application"),
        db.UniqueConstraint("student_id", "internship_id", name="uq_student_internship_application"),
    )

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey("jobs.id", ondelete="CASCADE"))
    internship_id = db.Column(db.Integer, db.ForeignKey("internships.id", ondelete="CASCADE"))
    applicant_name = db.Column(db.String(120))
    applicant_email = db.Column(db.String(120))
    applicant_mobile = db.Column(db.String(20))
    cover_letter = db.Column(db.Text)
    status = db.Column(db.String(30), default="Applied", nullable=False)
    applied_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    student = db.relationship("Student", back_populates="applications")
    job = db.relationship("Job", back_populates="applications")
    internship = db.relationship("Internship", back_populates="applications")

    @property
    def opportunity_title(self):
        return self.job.title if self.job else self.internship.title if self.internship else "Removed opportunity"

    @property
    def company_name(self):
        return self.job.company_name if self.job else self.internship.company_name if self.internship else "-"


class CourseProgress(db.Model):
    __tablename__ = "course_progress"
    __table_args__ = (db.UniqueConstraint("student_id", "course_id", name="uq_student_course_progress"),)

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    completed = db.Column(db.Boolean, default=False, nullable=False)
    completed_at = db.Column(db.DateTime)
    student = db.relationship("Student", back_populates="course_progress")
    course = db.relationship("Course", back_populates="progress_records")

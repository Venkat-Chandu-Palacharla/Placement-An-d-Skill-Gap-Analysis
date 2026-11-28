-- Smart Placement and Internship Portal
-- MySQL 8.0+ schema
-- Run once as a MySQL user with CREATE DATABASE privileges.

CREATE DATABASE IF NOT EXISTS smart_placement_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE smart_placement_db;

CREATE TABLE IF NOT EXISTS students (
    id INT NOT NULL AUTO_INCREMENT,
    full_name VARCHAR(120) NOT NULL,
    username VARCHAR(40) NOT NULL,
    email VARCHAR(120) NOT NULL,
    mobile VARCHAR(20) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    college_name VARCHAR(160) NOT NULL,
    degree VARCHAR(80) NOT NULL,
    department VARCHAR(100) NOT NULL,
    graduation_year INT NOT NULL,
    created_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_students_username (username),
    UNIQUE KEY uq_students_email (email),
    KEY ix_students_email (email)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS admins (
    id INT NOT NULL AUTO_INCREMENT,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(120) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_admins_email (email),
    KEY ix_admins_email (email)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS career_roles (
    id INT NOT NULL AUTO_INCREMENT,
    title VARCHAR(120) NOT NULL,
    description TEXT,
    PRIMARY KEY (id),
    UNIQUE KEY uq_career_roles_title (title)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS skills (
    id INT NOT NULL AUTO_INCREMENT,
    name VARCHAR(80) NOT NULL,
    category VARCHAR(80) NOT NULL DEFAULT 'Technical',
    PRIMARY KEY (id),
    UNIQUE KEY uq_skills_name (name),
    KEY ix_skills_name (name)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS student_profiles (
    id INT NOT NULL AUTO_INCREMENT,
    student_id INT NOT NULL,
    career_role_id INT NULL,
    bio TEXT,
    projects TEXT,
    certifications TEXT,
    cgpa DECIMAL(3,2) NULL,
    percentage DECIMAL(5,2) NULL,
    resume_filename VARCHAR(255) NULL,
    updated_at DATETIME NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_student_profiles_student_id (student_id),
    CONSTRAINT fk_student_profiles_student
        FOREIGN KEY (student_id) REFERENCES students (id)
        ON DELETE CASCADE,
    CONSTRAINT fk_student_profiles_career_role
        FOREIGN KEY (career_role_id) REFERENCES career_roles (id)
        ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS student_skills (
    id INT NOT NULL AUTO_INCREMENT,
    student_id INT NOT NULL,
    skill_id INT NOT NULL,
    proficiency VARCHAR(20) NOT NULL DEFAULT 'Beginner',
    PRIMARY KEY (id),
    UNIQUE KEY uq_student_skill (student_id, skill_id),
    CONSTRAINT fk_student_skills_student
        FOREIGN KEY (student_id) REFERENCES students (id)
        ON DELETE CASCADE,
    CONSTRAINT fk_student_skills_skill
        FOREIGN KEY (skill_id) REFERENCES skills (id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS role_skills (
    role_id INT NOT NULL,
    skill_id INT NOT NULL,
    PRIMARY KEY (role_id, skill_id),
    CONSTRAINT fk_role_skills_role
        FOREIGN KEY (role_id) REFERENCES career_roles (id)
        ON DELETE CASCADE,
    CONSTRAINT fk_role_skills_skill
        FOREIGN KEY (skill_id) REFERENCES skills (id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS courses (
    id INT NOT NULL AUTO_INCREMENT,
    title VARCHAR(180) NOT NULL,
    skill_id INT NULL,
    description TEXT,
    level VARCHAR(30) NOT NULL DEFAULT 'Beginner',
    url VARCHAR(500) NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT fk_courses_skill
        FOREIGN KEY (skill_id) REFERENCES skills (id)
        ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS course_progress (
    id INT NOT NULL AUTO_INCREMENT,
    student_id INT NOT NULL,
    course_id INT NOT NULL,
    completed BOOLEAN NOT NULL DEFAULT FALSE,
    completed_at DATETIME NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_student_course_progress (student_id, course_id),
    CONSTRAINT fk_course_progress_student
        FOREIGN KEY (student_id) REFERENCES students (id)
        ON DELETE CASCADE,
    CONSTRAINT fk_course_progress_course
        FOREIGN KEY (course_id) REFERENCES courses (id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS jobs (
    id INT NOT NULL AUTO_INCREMENT,
    company_name VARCHAR(140) NOT NULL,
    title VARCHAR(160) NOT NULL,
    description TEXT NOT NULL,
    location VARCHAR(120) NOT NULL,
    salary VARCHAR(80) NULL DEFAULT 'Not disclosed',
    eligibility VARCHAR(255) NULL DEFAULT '',
    experience VARCHAR(100) NULL DEFAULT 'Fresher',
    deadline DATE NULL,
    application_url VARCHAR(500) NULL DEFAULT '',
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL,
    PRIMARY KEY (id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS internships (
    id INT NOT NULL AUTO_INCREMENT,
    company_name VARCHAR(140) NOT NULL,
    title VARCHAR(160) NOT NULL,
    description TEXT NOT NULL,
    duration VARCHAR(80) NOT NULL,
    stipend VARCHAR(80) NULL DEFAULT 'Unpaid',
    location VARCHAR(120) NOT NULL,
    eligibility VARCHAR(255) NULL DEFAULT '',
    deadline DATE NULL,
    application_url VARCHAR(500) NULL DEFAULT '',
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL,
    PRIMARY KEY (id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS job_skills (
    job_id INT NOT NULL,
    skill_id INT NOT NULL,
    PRIMARY KEY (job_id, skill_id),
    CONSTRAINT fk_job_skills_job
        FOREIGN KEY (job_id) REFERENCES jobs (id)
        ON DELETE CASCADE,
    CONSTRAINT fk_job_skills_skill
        FOREIGN KEY (skill_id) REFERENCES skills (id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS internship_skills (
    internship_id INT NOT NULL,
    skill_id INT NOT NULL,
    PRIMARY KEY (internship_id, skill_id),
    CONSTRAINT fk_internship_skills_internship
        FOREIGN KEY (internship_id) REFERENCES internships (id)
        ON DELETE CASCADE,
    CONSTRAINT fk_internship_skills_skill
        FOREIGN KEY (skill_id) REFERENCES skills (id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS applications (
    id INT NOT NULL AUTO_INCREMENT,
    student_id INT NOT NULL,
    job_id INT NULL,
    internship_id INT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'Applied',
    applied_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_student_job_application (student_id, job_id),
    UNIQUE KEY uq_student_internship_application (student_id, internship_id),
    CONSTRAINT ck_application_one_opportunity CHECK (
        (job_id IS NOT NULL AND internship_id IS NULL)
        OR
        (job_id IS NULL AND internship_id IS NOT NULL)
    ),
    CONSTRAINT fk_applications_student
        FOREIGN KEY (student_id) REFERENCES students (id)
        ON DELETE CASCADE,
    CONSTRAINT fk_applications_job
        FOREIGN KEY (job_id) REFERENCES jobs (id)
        ON DELETE CASCADE,
    CONSTRAINT fk_applications_internship
        FOREIGN KEY (internship_id) REFERENCES internships (id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

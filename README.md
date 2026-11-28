# Pathway – Smart Placement & Internship Portal with Skill-Gap Analysis

A web-based placement and internship management platform that helps students evaluate their career readiness, identify missing technical skills, discover learning opportunities, and track job and internship applications.

---

## 1. Project Overview

**Pathway** is a Smart Placement and Internship Portal developed to connect students with career opportunities and help them prepare for employment.

Students can create profiles, add technical skills, upload resumes, select career roles, and check their skill readiness. The system compares a student's existing skills with the skills required for a selected career role and calculates a readiness percentage.

Based on the identified skill gaps, the platform can recommend relevant courses. Students can also explore job and internship opportunities and monitor their application progress.

Administrators can manage student records, skills, career roles, courses, job listings, internships, and applications through a separate dashboard.

### Main Objectives

- Help students understand their current technical skill levels.
- Identify missing skills required for selected career roles.
- Calculate career readiness using skill matching.
- Recommend courses to improve technical skills.
- Provide a centralized platform for job and internship opportunities.
- Simplify placement and application management for administrators.

---

## 2. Key Features

### Student Module

| Feature | Description |
|---|---|
| Registration and Login | Secure student account creation and authentication. |
| Student Dashboard | Displays profile information, opportunities, and progress. |
| Profile Management | Manage education, college, department, graduation year, and other details. |
| Skill Management | Add technical skills and specify proficiency levels. |
| Resume Management | Upload and download supported resume documents. |
| Career Role Selection | Select a target career role for skill analysis. |
| Skill-Gap Analysis | Compare existing skills with career-role requirements. |
| Readiness Percentage | Calculate the percentage of required skills matched. |
| Course Recommendations | View courses related to missing skills. |
| Job Opportunities | Browse available job listings. |
| Internship Opportunities | Explore internship listings. |
| Application Tracking | Monitor application status and progress. |

### Admin Module

| Feature | Description |
|---|---|
| Admin Authentication | Separate administrator login. |
| Admin Dashboard | View placement-related information and statistics. |
| Student Management | View and manage student records. |
| Skills Management | Add and maintain technical skills. |
| Career Role Management | Manage career roles and required skills. |
| Course Management | Add, edit, and manage learning resources. |
| Job Management | Create and manage job listings. |
| Internship Management | Create and manage internship listings. |
| Application Management | Review applications and update their statuses. |
| Reports and Analytics | View placement-related reports and statistics. |

---

## 3. Skill-Gap Analysis

Skill-gap analysis is one of the main features of Pathway.

It compares the technical skills a student possesses with the skills required for a selected career role.

### How It Works

1. The student selects a career role.
2. The system retrieves the skills required for that role.
3. The system compares those requirements with the student's skills.
4. It identifies matched and missing skills.
5. It calculates the readiness percentage.
6. It provides relevant course recommendations for skill improvement.

### Readiness Calculation

```python
readiness_percentage = (
    matched_skills / total_required_skills
) * 100
```

### Example

Suppose a student selects the Python Developer role.

**Required skills:**

- Python
- SQL
- HTML
- CSS
- Flask
- REST API
- Git

**Student's existing skills:**

- Python
- SQL
- HTML
- CSS

**Calculation:**

```text
Total required skills = 7
Matched skills = 4

Readiness = (4 / 7) × 100

Readiness = 57.14%
```

**Result:**

| Category | Result |
|---|---|
| Career Role | Python Developer |
| Required Skills | 7 |
| Matched Skills | 4 |
| Missing Skills | 3 |
| Readiness | 57.14% |

The system identifies Flask, REST API, and Git as missing skills.

*Note: The readiness percentage is an indicative skill-match score. It is not a guarantee of job placement or employment eligibility.*

---

## 4. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Flask | Backend web framework |
| HTML5 | Web page structure |
| CSS3 | Styling and layout |
| Bootstrap 5 | Responsive user interface |
| JavaScript | Frontend interactions |
| Jinja2 | Dynamic HTML template rendering |
| MySQL | Main relational database |
| Flask-SQLAlchemy | Database operations and ORM |
| PyMySQL | MySQL database connectivity |
| Pandas | Data processing and reporting |
| Chart.js | Dashboard charts and visualizations |
| Flask-WTF | Form handling and CSRF protection |
| Werkzeug | Password hashing and authentication utilities |

---

## 5. System Architecture

Pathway follows a modular Flask application architecture.

### Architecture Diagram

```text
             STUDENT / ADMIN
                    |
                    v
             FRONTEND LAYER
        HTML | CSS | Bootstrap 5
          JavaScript | Chart.js
                    |
                    v
              FLASK BACKEND
          Routes and Controllers
                    |
          +---------+---------+
          |         |         |
          v         v         v
       Student    Admin    Main Routes
       Routes     Routes
          |         |
          +---------+
                    |
                    v
             SERVICE LAYER
          Skill-Gap Analysis
          Course Recommendations
          Skill Matching
                    |
                    v
             SQLALCHEMY ORM
                    |
                    v
               MYSQL DATABASE
```

### Architecture Explanation

**Frontend Layer**

Provides the interface through which students and administrators interact with the application.

**Backend Layer**

Flask handles requests, authentication, sessions, application logic, and communication between the frontend and database.

**Service Layer**

Contains reusable business logic for skill-gap analysis, course recommendations, and opportunity matching.

**Database Layer**

MySQL stores student information, skills, career roles, courses, opportunities, and application records.

### Application Request Flow

1. A student or administrator performs an action on the website.
2. The frontend sends a request to the Flask backend.
3. Flask processes the request through the appropriate route.
4. The backend uses SQLAlchemy to retrieve or update database records.
5. The result is returned to the frontend.
6. The page displays the updated information.

---

## 6. Database Design

Pathway uses MySQL as its primary database and Flask-SQLAlchemy for database operations.

### Database Tables

| Table | Purpose |
|---|---|
| `students` | Stores student account information. |
| `admins` | Stores administrator account information. |
| `student_profiles` | Stores student education and profile details. |
| `skills` | Stores available technical skills. |
| `student_skills` | Connects students with their skills and proficiency levels. |
| `career_roles` | Stores available career roles. |
| `role_skills` | Defines the skills required for each career role. |
| `courses` | Stores learning resources and course information. |
| `course_progress` | Tracks student course progress. |
| `jobs` | Stores job opportunity information. |
| `internships` | Stores internship opportunity information. |
| `job_skills` | Connects job listings with required skills. |
| `internship_skills` | Connects internships with required skills. |
| `applications` | Stores student job and internship applications. |

### Important Database Relationships

- A student has one profile.
- A student can have multiple technical skills.
- A student can submit multiple applications.
- A career role can require multiple skills.
- A course can be associated with student progress records.
- A job or internship can require multiple skills.
- Students and skills have a many-to-many relationship.
- Career roles and skills have a many-to-many relationship.

### Database Connection

The application uses Flask-SQLAlchemy to communicate with MySQL through PyMySQL.

Database configuration is provided through environment variables rather than hard-coded credentials.

---

## 7. Project Folder Structure

```text
Placements and Skill Gap/
│
├── app/
│   ├── __init__.py
│   ├── constants.py
│   ├── extensions.py
│   │
│   ├── models/
│   │   └── __init__.py
│   │
│   ├── routes/
│   │   ├── admin.py
│   │   ├── auth.py
│   │   ├── main.py
│   │   └── student.py
│   │
│   ├── services/
│   │   ├── matching.py
│   │   ├── recommendations.py
│   │   └── skill_gap.py
│   │
│   ├── static/
│   │   ├── css/
│   │   │   └── app.css
│   │   └── js/
│   │       └── app.js
│   │
│   ├── templates/
│   │   ├── admin/
│   │   ├── auth/
│   │   ├── main/
│   │   ├── student/
│   │   └── base.html
│   │
│   └── seed.py
│
├── database/
│   └── mysql_setup.sql
│
├── instance/
├── tests/
│   └── test_app.py
│
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
└── run.py
```

### Important Directories

- `app/routes/` – Application routes and request handling.
- `app/models/` – SQLAlchemy database models.
- `app/services/` – Skill analysis, matching, and recommendation logic.
- `app/templates/` – HTML pages rendered using Jinja2.
- `app/static/` – CSS and JavaScript files.
- `database/` – MySQL database setup script.
- `tests/` – Application tests.

---

## 8. Installation and Setup

Follow these instructions to run the project locally.

### Prerequisites

Install the following software:

- Python 3.10 or later.
- MySQL Server.
- MySQL Workbench (optional).
- Git.
- Visual Studio Code or another code editor.

### Step 1: Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
```

Move into the project directory:

```bash
cd "Placements and Skill Gap"
```

### Step 2: Create a Virtual Environment

```bash
python -m venv .venv
```

### Step 3: Activate the Virtual Environment

**Windows:**

```bash
.venv\Scripts\activate
```

**Linux / macOS:**

```bash
source .venv/bin/activate
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Configure MySQL

1. Start your MySQL server.
2. Open MySQL Workbench or your MySQL command-line client.
3. Execute the SQL setup script:

```text
database/mysql_setup.sql
```

4. Confirm that the database has been created.
5. Configure the database connection in your `.env` file.

### Step 6: Configure Environment Variables

Create a `.env` file in the project root directory.

Example:

```env
SECRET_KEY=replace_with_a_secure_random_secret
DATABASE_URL=mysql+pymysql://USERNAME:PASSWORD@localhost/smart_placement_db
```

Replace:

- `USERNAME` with your MySQL username.
- `PASSWORD` with your MySQL password.
- The secret key with a secure random value.

Do not upload your actual `.env` file to GitHub.

### Step 7: Initialize the Database

Run:

```bash
flask --app run.py init-db
```

This initializes the database tables and seed data through the application's CLI command.

### Step 8: Create an Admin Account

```bash
flask --app run.py create-admin
```

Follow the prompts to create the administrator account.

### Step 9: Run the Application

```bash
python run.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000/
```

The application should display the Pathway home page if the configuration and startup are successful.

---

## 9. Running Tests

The project includes application tests under the `tests/` directory.

Run the tests using:

```bash
pytest
```

For additional diagnostic output:

```bash
pytest -v
```

Ensure the required dependencies and test configuration are available before running the tests.

---

## 10. Security Features

The project includes security-related measures such as:

- Password hashing using Werkzeug.
- Session-based authentication.
- Separate student and administrator access.
- Role-based route protection.
- CSRF protection using Flask-WTF.
- Environment-based configuration for sensitive credentials.
- Resume upload size restrictions.
- File extension validation.
- Database relationships and constraints.

**Security recommendation:** Use HTTPS in production, keep dependencies updated, restrict access to uploaded resumes, and add stronger file-content validation and malware scanning before accepting untrusted documents.

---

## 11. Application Status Tracking

Students can monitor their applications through the portal.

| Status | Meaning |
|---|---|
| Applied | Application submitted successfully. |
| Under Review | Application is being reviewed. |
| Shortlisted | Student has been shortlisted. |
| Interview Scheduled | Interview has been scheduled. |
| Selected | Student has been selected. |
| Rejected | Application was not selected. |

Administrators can update application statuses through the admin dashboard.

---

## 12. Future Enhancements

Possible improvements for future versions include:

- AI-powered resume analysis.
- Advanced career recommendations.
- More detailed skill assessment tests.
- Email notifications for application updates.
- Interview preparation resources.
- Advanced placement analytics.
- Integration with verified external job portals.
- Improved resume security and document validation.

These are proposed enhancements and should not be considered implemented features unless added to the application.

---

## 13. Contribution

Contributions and suggestions are welcome.

To contribute:

1. Fork the repository.
2. Create a new feature branch.
3. Make your changes.
4. Test your changes.
5. Submit a pull request with a clear description.

---

## 14. Project Information

| Detail | Information |
|---|---|
| Project Name | Pathway |
| Project Type | Web-Based Application |
| Domain | Placement and Internship Management |
| Backend | Python Flask |
| Frontend | HTML, CSS, Bootstrap 5, JavaScript |
| Database | MySQL |
| ORM | Flask-SQLAlchemy |

---

## 15. License

Add a license file to the repository if you intend to distribute this project under an open-source license.

---

## AI Project Guide

To enable it locally, add `OPENAI_API_KEY` to the ignored `.env` file and restart the app. You can optionally set `OPENAI_MODEL` to another model available to your API project; the default is `gpt-6-luna`. On Railway, add these as web-service variables. Never put an API key in templates, JavaScript, or a committed file. OpenAI API usage has separate billing from ChatGPT subscriptions; check your API project's billing and usage limits before enabling it.

Without `OPENAI_API_KEY`, students can still open the chat page, but sending a message returns a configuration message.

## Live Job Search

The public and student opportunity pages show jobs and internship-type roles from Remotive's free public API alongside listings created by the placement team. Remotive does not require an API key. The feed contains remote roles; internships are separated using its `job_type` field (or an internship title when that field is blank). Listings are delayed by 24 hours, and Remotive's terms require the site to be named as the source and each listing to link back to Remotive. Pathway caches the feed for six hours and filters the cached results locally, following Remotive's recommendation to request the feed only a few times per day. See the [Remotive API documentation and terms](https://github.com/remotive-com/remote-jobs-api).

The starter database also includes clearly labeled **DEMO** jobs in Indian cities and a demo internship for preview/testing only. They are fictional, have no real application links, and cannot be applied to. Seed them into an existing local database by running `flask --app run.py init-db`.

Students can select **Apply now** on a placement-team job or internship to submit their contact details and an optional cover letter. Applications appear in the student tracker and the placement team's application review page. External Remotive and Adzuna listings open at their source for applying. On an existing database, run `flask --app run.py init-db` once after upgrading to add the application detail fields.

Remotive results are not saved to the portal database, skill-matched, or tracked in the application tracker. They may not include local or on-site India roles. Adzuna is still available as an optional additional source; its results link out to Adzuna and may have shortened descriptions. External job sources do not replace listings managed by the placement team.

Create an application at [Adzuna Developer](https://developer.adzuna.com/signup) to receive a separate `app_id` and `app_key`, then put them in the ignored local `.env` file:

```text
ADZUNA_APP_ID=your-adzuna-app-id
ADZUNA_APP_KEY=your-adzuna-app-key
ADZUNA_COUNTRY=in
```

Restart the app after configuring these values. The OpenAI API key is not a job-search credential. Do not put either provider's credentials in templates, JavaScript, or committed files. See the [Adzuna API overview](https://developer.adzuna.com/overview) and [search endpoint documentation](https://developer.adzuna.com/docs/search) for supported markets, access requirements, and terms.

**Pathway – Build Your Skills. Discover Opportunities. Prepare for Your Career.**

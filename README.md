Smart Placement & Internship Portal with Skill-Gap Analysis
Pathway is a web-based placement and career-preparation portal developed using Python, Flask, MySQL, HTML, CSS, Bootstrap, and JavaScript. It helps students understand their career readiness, identify missing technical skills, discover learning resources, and explore job and internship opportunities.

The application has two main roles: Student and Admin. Students manage their profiles, skills, resumes, courses, and applications. Administrators manage the student directory, career roles, skills, courses, opportunities, and application statuses.
Table of Contents
- Project Overview
- Objectives
- Main Features
- Skill-Gap Analysis
- Technology Stack
- Application Architecture
- Project Structure
- Database Design
- Installation and Setup
- Environment Configuration
- Run the Application
- Create an Admin Account
- Run Tests
- Security Notes
- Limitations and Future Enhancements
- Contributing
Project Overview
Finding a suitable job or internship can be difficult when students are unsure whether their current skills meet an employer's requirements. This project provides a single platform where students can maintain their career profiles, compare their skills with the requirements of a selected career role, and find areas where they need further learning.

The Skill-Gap Analysis feature compares the skills recorded in a student's profile with the skills associated with a selected career role. It calculates a readiness percentage and identifies the skills that are still missing. The portal can then recommend courses associated with those missing skills.

The application also includes job and internship listings, skill-overlap matching, application tracking, and an administration area for managing portal data.
Objectives
- Provide students with a central place to manage career and educational information.
- Allow students to record technical skills and proficiency levels.
- Compare student skills with the requirements of a selected career role.
- Calculate and display a career-readiness percentage.
- Identify missing skills and suggest relevant courses.
- Help students discover jobs and internships.
- Allow students to submit applications through the portal and track their status.
- Give administrators tools to manage students, learning resources, opportunities, and applications.
Main Features
Student Module
- Student registration, login, and logout.
- Student profile management, including education details.
- Add and manage technical skills with proficiency levels.
- Select a target career role.
- Upload and download a resume.
- Analyze PDF, legacy DOC, and DOCX resumes to add detected catalog skills, fill blank profile details (summary, projects, certifications, and education metrics), and recalculate readiness for the selected career goal. Image-only scanned PDFs require OCR and are not analyzed automatically.
- View skill-gap analysis and readiness percentage.
- Identify skills missing for the selected career role.
- View course recommendations and maintain course progress.
- Browse and filter job and internship opportunities.
- View opportunity skill matching.
- Apply for jobs and internships.
- Track application status and application history.
Admin Module
- Separate administrator login.
- Create an administrator account through the command line.
- View the admin dashboard and placement reports.
- View and manage student records.
- Create, edit, and delete skills.
- Create, edit, and delete career roles and their required skills.
- Create, edit, and delete courses.
- Create, edit, and delete job listings and internship listings.
- Review student applications and update their statuses.
Application Statuses
The portal defines the following application statuses:
- Applied
- Under Review
- Shortlisted
- Interview Scheduled
- Selected
- Rejected
Skill-Gap Analysis
Skill-Gap Analysis helps a student compare their current technical skills with the skills required for a selected career role.
Formula
Readiness Percentage =
(Number of Matched Required Skills / Total Required Skills) * 100
Example
Suppose the selected role is Python Developer and it requires these seven skills:
Required Skill	Student Has the Skill?
Python	Yes
SQL	Yes
HTML	Yes
CSS	Yes
Flask	No
REST API	No
Git	No


The student has 4 matching skills out of 7 required skills.
Readiness = (4 / 7) * 100
          = 57.14%
The portal displays the readiness percentage and the missing skills. Relevant courses can help the student work towards improving those missing skills.
The readiness percentage is a skill-overlap calculation. It should be treated as an indicative measure, not a guarantee of job selection or professional proficiency.

Technology Stack
Layer	Technology	Purpose
Frontend	HTML5, CSS3	Page structure and styling
UI Framework	Bootstrap 5	Responsive layouts and components
Browser scripting	JavaScript	Client-side interactions
Charts	Chart.js	Dashboard and report visualizations
Backend	Python, Flask	Application routes and server-side logic
ORM	Flask-SQLAlchemy	Database models and queries
Database driver	PyMySQL	MySQL connectivity
Database	MySQL 8.0+	Persistent application data
Local development database	SQLite	Optional local demonstration
Data analysis	Pandas	Aggregation for reports
Forms and security	Flask-WTF	CSRF protection
Configuration	python-dotenv	Environment variable loading


Application Architecture
The application follows a Flask application-factory structure and separates routes, database models, services, templates, and static assets.
User's Browser
      |
      v
HTML / CSS / Bootstrap / JavaScript
      |
      v
Flask Routes (Blueprints)
      |
      +----------------------+
      |                      |
      v                      v
Application Services     SQLAlchemy Models
      |                      |
      v                      v
Skill-gap analysis       MySQL Database
Recommendations          (SQLite for local demo)
Opportunity matching
      |
      v
Response rendered using Jinja2 templates
      |
      v
User's Browser
Main Application Areas
- Routes: Handle public pages, authentication, student actions, and administrator actions.
- Models: Define database entities and relationships using SQLAlchemy.
- Services: Contain skill-gap, recommendation, and opportunity-matching logic.
- Templates: Render the web pages using Jinja2 and Bootstrap.
- Static files: Store CSS and JavaScript.
- Database setup: Contains the MySQL schema script.
Project Structure
Placements and Skill Gap/
│
├── app/
│   ├── __init__.py
│   ├── constants.py
│   ├── extensions.py
│   ├── models/
│   │   └── __init__.py
│   ├── routes/
│   │   ├── auth.py
│   │   ├── main.py
│   │   ├── student.py
│   │   └── admin.py
│   ├── services/
│   │   ├── skill_gap.py
│   │   ├── recommendations.py
│   │   └── matching.py
│   ├── static/
│   │   ├── css/
│   │   │   └── app.css
│   │   └── js/
│   │       └── app.js
│   ├── templates/
│   └── seed.py
│
├── database/
│   └── mysql_setup.sql
│
├── instance/
│   └── (local database and private uploaded files)
│
├── tests/
│   └── test_app.py
│
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── run.py
Important Source Files
File	Responsibility
run.py	Creates and runs the Flask application
app/__init__.py	Application factory, configuration, blueprints, access checks, and CLI commands
app/extensions.py	Shared SQLAlchemy database extension
app/models/__init__.py	Database models and relationships
app/routes/auth.py	Student and admin authentication routes
app/routes/student.py	Student dashboard, profile, skills, courses, opportunities, and applications
app/routes/admin.py	Admin dashboard, management features, application review, and reports
app/routes/main.py	Public home page and opportunity listings
app/services/skill_gap.py	Career-role skill comparison and readiness calculation
app/services/recommendations.py	Course recommendations
app/services/matching.py	Job and internship skill matching
app/seed.py	Starter skills, roles, courses, and sample opportunity data
database/mysql_setup.sql	MySQL database and table creation script
tests/test_app.py	Application workflow tests


Database Design
The project uses SQLAlchemy models and supports MySQL as its primary database.
Table	Purpose
students	Student account and registration information
admins	Separate administrator accounts
student_profiles	Student bio, projects, certifications, academic information, career role, and resume filename
skills	Shared technical skills catalog
student_skills	Skills associated with students and their proficiency levels
career_roles	Career roles selected by students
role_skills	Required skills associated with career roles
courses	Learning resources associated with skills
course_progress	Student course-completion records
jobs	Job opportunity details
internships	Internship opportunity details
job_skills	Skills associated with job listings
internship_skills	Skills associated with internship listings
applications	Student applications and their statuses


Key Relationships
- A student has one student profile.
- A student can have multiple skills, applications, and course-progress records.
- A career role can require multiple skills, and a skill can be required by multiple career roles.
- Jobs and internships can each be associated with multiple skills.
- An application belongs to one student and references either a job or an internship.
- Database constraints help prevent duplicate applications to the same opportunity.
Installation and Setup
Prerequisites
Install the following before running the project:
- Python 3.11 or newer
- MySQL 8.0+ (for the MySQL setup)
- Git
- A web browser
1. Clone the Repository
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd <YOUR_PROJECT_FOLDER>
Replace the URL and folder name with your actual GitHub repository details.
2. Create a Virtual Environment
Windows PowerShell:
py -m venv .venv
.venv\Scripts\Activate.ps1
Windows Command Prompt:
py -m venv .venv
.venv\Scripts\activate
macOS / Linux:
python3 -m venv .venv
source .venv/bin/activate
3. Install Dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt
4. Configure Environment Variables
Copy .env.example to .env.

Windows PowerShell:
Copy-Item .env.example .env
Windows Command Prompt:
copy .env.example .env
Open .env and set your own secret key and database connection details. See Environment Configuration.
5. Configure MySQL
Create the database and tables using the supplied SQL script.

You can run database/mysql_setup.sql in MySQL Workbench or from the MySQL command line:
mysql -u root -p < database/mysql_setup.sql
Then update DATABASE_URL in .env with the username and password of your MySQL database user.

The application's init-db command also creates the SQLAlchemy tables and inserts starter catalog data. Use the SQL script to create the database/schema, then run the application initialization command.
Environment Configuration
The .env.example file contains these settings:
SECRET_KEY=replace-with-a-long-random-secret
DATABASE_URL=mysql+pymysql://placement_user:your_password@localhost/smart_placement_db?charset=utf8mb4
ALLOW_LOCAL_SQLITE=0
UPLOAD_FOLDER=instance/resumes
MAX_CONTENT_LENGTH=5242880
Variable	Description
SECRET_KEY	Secret key used by Flask sessions and security features
DATABASE_URL	SQLAlchemy database connection URL
ALLOW_LOCAL_SQLITE	Set to 1 to permit SQLite for local development
UPLOAD_FOLDER	Location used to store uploaded resumes
MAX_CONTENT_LENGTH	Maximum request size in bytes; default is 5 MB


MySQL Connection Example
DATABASE_URL=mysql+pymysql://placement_user:your_password@localhost/smart_placement_db?charset=utf8mb4
ALLOW_LOCAL_SQLITE=0
Create the MySQL user and grant it the permissions required by the application. Replace the example username and password with your own credentials.
Optional SQLite Local Demo
SQLite is supported only when explicitly enabled:
SECRET_KEY=use-a-long-random-local-secret
DATABASE_URL=sqlite:///smart_placement.db
ALLOW_LOCAL_SQLITE=1
Do not use the example secret in a deployed application. Do not commit your .env file.
Run the Application
After installing dependencies and configuring .env, initialize the database and starter catalog:
flask --app run.py init-db
Start the Flask application:
python run.py
Open the following address in your browser:
http://127.0.0.1:5000
Register a student account from the application home page to explore the student features.
Create an Admin Account
Admin accounts are created from the command line rather than through the student registration page.

Run:
flask --app run.py create-admin
Enter the administrator's name, email address, and password when prompted.

Then open the admin login page:
http://127.0.0.1:5000/auth/admin-login
Use the administrator credentials you created.
Run Tests
The project includes workflow tests configured to use an isolated in-memory SQLite database.

Run:
python -m unittest discover -s tests -v
Review the test output to confirm which tests passed or failed in your environment.
Security Notes
- Passwords are stored as Werkzeug password hashes rather than plain text.
- CSRF protection is enabled for forms through Flask-WTF.
- Student and admin routes use role-based session checks.
- Resume uploads are limited to PDF, DOC, and DOCX extensions and have a default maximum request size of 5 MB.
- Resume files are stored outside the public static directory and are served through an authenticated student route.
- Use a strong, unique SECRET_KEY.
- Do not commit .env, database credentials, real student information, or uploaded resumes.
- Use HTTPS and a least-privilege database account when deploying.
- Keep Flask debug mode disabled in production and use a production WSGI server.
Limitations and Future Enhancements
The current project provides portal-based opportunity listings and application tracking. It does not automatically scrape external job boards or send email notifications. External application URLs may be stored as opportunity metadata.

Possible future improvements include:
- Email notifications for application status changes.
- More advanced resume feedback and skill recommendations.
- More advanced career and opportunity recommendations.
- Additional placement analytics and downloadable reports.
- Integration with verified external job and internship sources.
- More extensive automated and browser-based testing.
Contributing
Contributions, suggestions, and bug reports are welcome.
1. Fork the repository.
2. Create a feature branch.
3. Make and test your changes.
4. Commit your changes with a clear message.
5. Open a pull request describing the update.
Project Information
Project Name: Smart Placement & Internship Portal with Skill-Gap Analysis
Application Name: Pathway
Project Type: Web Application
Domain: Career Guidance, Skill Assessment, Placements, and Internships
Backend: Python Flask
Database: MySQL

## Shared Deployment (Railway)

The repository includes `railway.json` for the production web process. To give students and administrators one shared application and database:

1. Create a Railway project from this GitHub repository and the `main` branch.
2. Add a MySQL service to the Railway project.
3. Set these variables on the web service. Replace `MySQL` with the exact name of the database service if it differs:
   - `DATABASE_URL=${{MySQL.MYSQL_URL}}`
   - `ALLOW_LOCAL_SQLITE=0`
   - `COOKIE_SECURE=1`
   - `SECRET_KEY` to a newly generated random value (never reuse or commit a local secret).
   - `OPENAI_API_KEY` to a key from your OpenAI API project if you want the AI career assistant enabled.
   - `OPENAI_MODEL=gpt-6-luna` (optional; this is the default).
4. Attach a persistent volume to the web service at `/app/instance` so uploaded resumes survive redeploys.
5. Deploy the web service. Open its shell and run `flask --app run.py init-db` once, then run `flask --app run.py create-admin` for each administrator. Do not run `init-db` on every deployment because it also reseeds starter catalog data.
6. Generate a public domain for the web service and share that URL. Students and administrators sign in through the same hosted app.

The local SQLite database and local administrator accounts are not copied to Railway. Create the administrator accounts against the deployed database using the CLI commands above. Keep the MySQL service private; the web service connects to it through Railway's internal service URL.

Railway's free plan has limited monthly usage credits. App and database usage may exceed the free allowance; review [current Railway pricing](https://railway.com/pricing) before deploying.

## AI Career Assistant

Students can open **AI career assistant** from the student navigation. It uses the student's saved skill levels, career goal, readiness, missing skills, and matching course titles to provide career-preparation guidance. The chat history is held only in the current page, and the Responses API request disables response storage. The student's message and profile summary are sent to OpenAI for each reply.

To enable it locally, add `OPENAI_API_KEY` to the ignored `.env` file and restart the app. You can optionally set `OPENAI_MODEL` to another model available to your API project; the default is `gpt-6-luna`. On Railway, add these as web-service variables. Never put an API key in templates, JavaScript, or a committed file. OpenAI API usage has separate billing from ChatGPT subscriptions; check your API project's billing and usage limits before enabling it.

Without `OPENAI_API_KEY`, students can still open the chat page, but sending a message returns a configuration message.

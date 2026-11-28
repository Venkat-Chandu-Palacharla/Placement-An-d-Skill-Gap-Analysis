from app.extensions import db
from app.models import CareerRole, Course, Internship, Job, Skill

DEFAULT_SKILLS = [
    "Python", "Java", "C", "C++", "HTML", "CSS", "JavaScript", "SQL", "Flask", "Django", "React",
    "Machine Learning", "Data Analysis", "Git", "REST APIs", "Data Structures", "Pandas", "Communication",
]
ROLE_CATALOG = {
    "Python Developer": ["Python", "SQL", "Flask", "Git", "REST APIs", "Data Structures"],
    "Java Developer": ["Java", "SQL", "Git", "Data Structures"],
    "Full Stack Developer": ["HTML", "CSS", "JavaScript", "React", "Python", "SQL", "Git", "REST APIs"],
    "Web Developer": ["HTML", "CSS", "JavaScript", "React", "Git"],
    "Data Analyst": ["Python", "SQL", "Data Analysis", "Pandas", "Communication"],
    "Machine Learning Engineer": ["Python", "SQL", "Machine Learning", "Pandas", "Data Structures", "Git"],
}
COURSE_CATALOG = [
    ("Python Foundations", "Python", "Build confidence with Python syntax, data structures, and practical exercises.", "Beginner", "https://docs.python.org/3/tutorial/"),
    ("Java Foundations", "Java", "Learn Java syntax, object-oriented programming, and core language concepts.", "Beginner", "https://dev.java/learn/"),
    ("C Programming", "C", "Practice C fundamentals, functions, arrays, and memory concepts.", "Beginner", "https://www.learn-c.org/"),
    ("C++ Programming", "C++", "Study C++ fundamentals, classes, templates, and standard library use.", "Beginner", "https://www.learncpp.com/"),
    ("HTML Essentials", "HTML", "Structure accessible web pages with semantic HTML.", "Beginner", "https://developer.mozilla.org/en-US/docs/Learn/HTML"),
    ("CSS Layout and Styling", "CSS", "Build responsive layouts and style web interfaces with CSS.", "Beginner", "https://developer.mozilla.org/en-US/docs/Learn/CSS"),
    ("Modern JavaScript", "JavaScript", "Learn the language fundamentals behind interactive web interfaces.", "Beginner", "https://developer.mozilla.org/en-US/docs/Learn/JavaScript"),
    ("SQL for Data Work", "SQL", "Practice querying, joining, and aggregating relational data.", "Beginner", "https://www.w3schools.com/sql/"),
    ("Flask Web Development", "Flask", "Create database-backed web applications using Flask.", "Intermediate", "https://flask.palletsprojects.com/en/stable/tutorial/"),
    ("Build Your First Django App", "Django", "Follow Django's tutorial to build a data-driven web application.", "Beginner", "https://docs.djangoproject.com/en/stable/intro/tutorial01/"),
    ("React Learn", "React", "Build user interfaces from reusable React components.", "Beginner", "https://react.dev/learn"),
    ("Machine Learning Crash Course", "Machine Learning", "Explore supervised learning, feature engineering, and evaluation.", "Intermediate", "https://developers.google.com/machine-learning/crash-course"),
    ("Data Analysis Essentials", "Data Analysis", "Use practical tutorials to explore and analyze tabular data.", "Intermediate", "https://pandas.pydata.org/docs/getting_started/intro_tutorials/"),
    ("Git Version Control", "Git", "Track changes and collaborate with Git and GitHub.", "Beginner", "https://docs.github.com/en/get-started/using-git/about-git"),
    ("REST API Fundamentals", "REST APIs", "Understand HTTP methods, resources, and API request patterns.", "Beginner", "https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods"),
    ("Data Structures and Algorithms", "Data Structures", "Study core data structures and algorithmic problem solving.", "Intermediate", "https://opendsa-server.cs.vt.edu/ODSA/Books/Everything/html/"),
    ("Pandas Getting Started", "Pandas", "Load, clean, transform, and analyze tabular data with Pandas.", "Intermediate", "https://pandas.pydata.org/docs/getting_started/intro_tutorials/"),
    ("Communication Skills for Engineers", "Communication", "Practice clear written, verbal, and collaborative communication.", "Beginner", "https://www.coursera.org/learn/wharton-communication-skills"),
]
DEMO_INDIA_JOBS = [
    (
        "DEMO: Junior Python Developer", "Bengaluru, India", "₹5-8 LPA (demo)", "0-1 years",
        "DEMO ONLY: Fictional sample listing for preview and testing. This is not a real vacancy. "
        "Build and test Python web features with a sample product team.",
        ["Python", "SQL", "Flask", "Git"],
    ),
    (
        "DEMO: Frontend Developer", "Hyderabad, India", "₹4-6 LPA (demo)", "Fresher",
        "DEMO ONLY: Fictional sample listing for preview and testing. This is not a real vacancy. "
        "Practice building responsive interfaces with HTML, CSS, and JavaScript.",
        ["HTML", "CSS", "JavaScript", "React"],
    ),
    (
        "DEMO: Data Analyst Trainee", "Pune, India", "₹4-7 LPA (demo)", "0-1 years",
        "DEMO ONLY: Fictional sample listing for preview and testing. This is not a real vacancy. "
        "Explore sample datasets and prepare simple analysis reports.",
        ["Python", "SQL", "Data Analysis", "Pandas"],
    ),
    (
        "DEMO: Junior Java Developer", "Chennai, India", "₹5-7 LPA (demo)", "Fresher",
        "DEMO ONLY: Fictional sample listing for preview and testing. This is not a real vacancy. "
        "Work through sample Java services and database exercises.",
        ["Java", "SQL", "Git", "Data Structures"],
    ),
]


def seed_database():
    skills = {}
    for name in DEFAULT_SKILLS:
        skill = Skill.query.filter_by(name=name).first()
        if skill is None:
            skill = Skill(name=name, category="Technical")
            db.session.add(skill)
        skills[name] = skill
    db.session.flush()

    for title, required_names in ROLE_CATALOG.items():
        role = CareerRole.query.filter_by(title=title).first()
        if role is None:
            role = CareerRole(title=title, description=f"Core skills for a {title} career.")
            db.session.add(role)
        role.skills = [skills[name] for name in required_names]

    for title, skill_name, description, level, url in COURSE_CATALOG:
        if not Course.query.filter_by(title=title).first():
            db.session.add(Course(title=title, skill=skills[skill_name], description=description, level=level, url=url))

    for title, location, salary, experience, description, skill_names in DEMO_INDIA_JOBS:
        company_name = "Pathway Demo Employer"
        if not Job.query.filter_by(company_name=company_name, title=title).first():
            db.session.add(Job(
                company_name=company_name,
                title=title,
                description=description,
                location=location,
                salary=salary,
                eligibility="DEMO ONLY: Fictional sample opportunity; not a real vacancy.",
                experience=experience,
                application_url="",
                skills=[skills[name] for name in skill_names],
            ))
    starter_internship = Internship.query.filter_by(
        company_name="Brightside Analytics",
        title="Data Analyst Intern",
    ).first()
    if starter_internship and starter_internship.application_url == "https://example.com/internships":
        starter_internship.title = "DEMO: Data Analyst Intern"
        starter_internship.description = (
            "DEMO ONLY: Fictional sample listing for preview and testing. This is not a real vacancy. "
            + starter_internship.description
        )
        starter_internship.eligibility = "DEMO ONLY: Fictional sample opportunity; not a real vacancy."
        starter_internship.application_url = ""
        starter_internship.deadline = None
    elif Internship.query.count() == 0:
        db.session.add(Internship(
            company_name="Brightside Analytics", title="DEMO: Data Analyst Intern",
            description="DEMO ONLY: Fictional sample listing for preview and testing. This is not a real vacancy.",
            duration="12 weeks", stipend="₹20,000 / month (demo)", location="Remote",
            eligibility="DEMO ONLY: Fictional sample opportunity; not a real vacancy.",
            application_url="",
            skills=[skills[name] for name in ["Python", "SQL", "Data Analysis", "Pandas"]],
        ))
    db.session.commit()

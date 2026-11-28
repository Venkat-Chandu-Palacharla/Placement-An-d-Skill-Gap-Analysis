"""Extract text from supported resumes and match it to the skill catalog."""

import re
from io import BytesIO

from docx import Document
from legacy_doc import extract_text as extract_doc_text
from pypdf import PdfReader


SKILL_ALIASES = {
    "JavaScript": ("JS",),
    "Machine Learning": ("ML",),
    "Data Structures": ("data structures and algorithms", "DSA"),
    "REST APIs": ("REST API", "RESTful API", "RESTful APIs"),
    "C": ("C programming", "programming in C"),
    "C++": ("CPP", "C plus plus"),
}

SECTION_HEADINGS = {
    "summary", "professional summary", "profile", "objective", "career objective",
    "education", "academic background", "academics", "projects", "project experience",
    "certifications", "certificates", "licenses", "technical skills", "skills",
    "experience", "work experience", "employment", "internships", "achievements",
    "awards", "publications", "languages", "contact", "personal details",
}


def _resume_text(filename, content):
    extension = filename.rsplit(".", 1)[-1].lower()
    if extension == "pdf":
        reader = PdfReader(BytesIO(content))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if extension == "docx":
        document = Document(BytesIO(content))
        paragraphs = [paragraph.text for paragraph in document.paragraphs]
        tables = [cell.text for table in document.tables for row in table.rows for cell in row.cells]
        return "\n".join(paragraphs + tables)
    if extension == "doc":
        return extract_doc_text(content).text
    return ""


def _section(lines, names):
    start = None
    for index, line in enumerate(lines):
        heading = line.strip(" \t:-•*#").casefold()
        if heading in names:
            start = index + 1
            break
    if start is None:
        return ""
    collected = []
    for line in lines[start:]:
        if line.strip(" \t:-•*#").casefold() in SECTION_HEADINGS:
            break
        if line.strip():
            collected.append(line.strip())
    return "\n".join(collected)


def extract_resume_data(filename, content):
    """Extract common resume fields using text and labeled-section heuristics."""
    text = _resume_text(filename, content)
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    lines = [line.lstrip("•*-– ").strip() for line in lines if line.strip()]
    data = {}

    email = re.search(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", text, re.IGNORECASE)
    if email:
        data["email"] = email.group(0).lower()
    phone_matches = re.findall(r"(?<!\w)\+?\d[\d\s().-]{7,}\d(?!\w)", text)
    for phone in phone_matches:
        digits = re.sub(r"\D", "", phone)
        if 10 <= len(digits) <= 15:
            data["mobile"] = phone.strip()
            break

    summary = _section(lines, {"summary", "professional summary", "profile", "objective", "career objective"})
    if summary:
        data["bio"] = summary[:1600]
    projects = _section(lines, {"projects", "project experience"})
    if projects:
        data["projects"] = projects[:3000]
    certifications = _section(lines, {"certifications", "certificates", "licenses"})
    if certifications:
        data["certifications"] = certifications[:2000]

    education = _section(lines, {"education", "academic background", "academics"})
    education_text = education or "\n".join(
        line for line in lines if re.search(r"education|graduat|academic|university|college", line, re.IGNORECASE)
    )
    degree_pattern = re.compile(
        r"\b(?:B\.?\s?Tech\.?|M\.?\s?Tech\.?|B\.?\s?E\.?|M\.?\s?E\.?|"
        r"B\.?\s?Sc\.?|M\.?\s?Sc\.?|B\.?\s?Com\.?|M\.?\s?Com\.?|"
        r"B\.?\s?A\.?|M\.?\s?A\.?|B\.?\s?C\.?A\.?|M\.?\s?C\.?A\.?|"
        r"M\.?\s?B\.?A\.?|Ph\.?D\.?|Bachelor(?:'s)?|Master(?:'s)?(?:\s+of\s+[A-Za-z ]+)?|"
        r"Associate(?:'s)?(?:\s+of\s+[A-Za-z ]+)?|Diploma)\b",
        re.IGNORECASE,
    )
    degree = degree_pattern.search(education_text)
    if degree:
        data["degree"] = degree.group(0).strip()

    department_terms = (
        "Computer Science", "Computer Engineering", "Information Technology", "Data Science",
        "Electronics and Communication", "Electrical Engineering", "Mechanical Engineering",
        "Civil Engineering", "Artificial Intelligence", "Information Systems",
    )
    department = next((term for term in department_terms if re.search(re.escape(term), education_text, re.IGNORECASE)), None)
    if department:
        data["department"] = department

    college_line = next(
        (line for line in education_text.splitlines() if re.search(r"\b(?:university|college|institute)\b", line, re.IGNORECASE)),
        None,
    )
    if college_line:
        data["college_name"] = re.sub(r"^(?:college|university|institute)\s*[:|-]\s*", "", college_line, flags=re.IGNORECASE)[:160]

    year_lines = [line for line in education_text.splitlines() if re.search(r"graduat|expected|batch|academic year|class of", line, re.IGNORECASE)]
    years = re.findall(r"\b(?:19|20|21)\d{2}\b", "\n".join(year_lines or education_text))
    if years:
        year = int(years[-1])
        if 2000 <= year <= 2100:
            data["graduation_year"] = year

    for line in lines:
        cgpa_match = re.search(r"\b(?:cgpa|gpa)\s*[:=-]?\s*(\d{1,2}(?:\.\d{1,2})?)", line, re.IGNORECASE)
        percent_match = re.search(r"\b(?:percentage|percent|score)\s*[:=-]?\s*(\d{1,3}(?:\.\d{1,2})?)\s*%?", line, re.IGNORECASE)
        if cgpa_match:
            value = float(cgpa_match.group(1))
            if 0 <= value <= 10:
                data["cgpa"] = value
        if percent_match:
            value = float(percent_match.group(1))
            if 0 <= value <= 100:
                data["percentage"] = value
    if not data.get("degree") and not data.get("college_name") and lines:
        first_line = lines[0]
        if len(first_line) <= 80 and "@" not in first_line and not re.search(r"\d", first_line):
            data["full_name"] = first_line
    return data


def find_resume_skills(filename, content, skills):
    """Return catalog skills whose names or known aliases appear in resume text."""
    text = _resume_text(filename, content)
    found = []
    for skill in skills:
        terms = (skill.name, *SKILL_ALIASES.get(skill.name, ()))
        for term in terms:
            pattern = r"(?<!\w)" + r"\s+".join(re.escape(part) for part in term.split()) + r"(?!\w)"
            flags = 0 if term in {"C", "C++"} else re.IGNORECASE
            if re.search(pattern, text, flags):
                found.append(skill)
                break
    return found

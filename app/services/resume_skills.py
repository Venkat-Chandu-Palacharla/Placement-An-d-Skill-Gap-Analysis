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

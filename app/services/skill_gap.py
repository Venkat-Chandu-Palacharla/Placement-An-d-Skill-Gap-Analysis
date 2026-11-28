def analyze_skill_gap(student, role):
    """Compare a student's saved skills with the skills required for a role."""
    proficiency_by_name = {
        link.skill.name.casefold(): link.proficiency
        for link in student.skills
    }
    required = sorted(role.skills, key=lambda skill: skill.name.casefold())
    available = [skill for skill in required if skill.name.casefold() in proficiency_by_name]
    missing = [skill for skill in required if skill.name.casefold() not in proficiency_by_name]
    readiness = round(len(available) / len(required) * 100) if required else 0
    return {
        "required": required,
        "available": available,
        "missing": missing,
        "readiness": readiness,
        "proficiency_by_name": proficiency_by_name,
    }

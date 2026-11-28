def match_percentage(student_skill_names, required_skills):
    required_names = {skill.name.casefold() for skill in required_skills}
    if not required_names:
        return 0
    student_names = {name.casefold() for name in student_skill_names}
    return round(len(required_names & student_names) / len(required_names) * 100)

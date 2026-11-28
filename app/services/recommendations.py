from app.models import Course, CourseProgress


def recommend_courses(student, target_skills):
    """Return unfinished courses grouped by the missing skills they teach."""
    skill_ids = [skill.id for skill in target_skills]
    if not skill_ids:
        return {}

    completed_ids = {
        course_id
        for (course_id,) in CourseProgress.query.with_entities(CourseProgress.course_id)
        .filter_by(student_id=student.id, completed=True)
        .all()
    }
    courses = Course.query.filter(Course.skill_id.in_(skill_ids)).order_by(Course.title).all()
    grouped = {skill_id: [] for skill_id in skill_ids}
    for course in courses:
        if course.id not in completed_ids:
            grouped.setdefault(course.skill_id, []).append(course)
    return grouped

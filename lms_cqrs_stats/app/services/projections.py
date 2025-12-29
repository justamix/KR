"""Helpers that keep read-model projections in sync."""
from __future__ import annotations

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.models import Course, CourseProjection, Enrollment, EnrollmentStatus


def refresh_course_projection(db: Session, course_id: int) -> CourseProjection:
    """Recompute a single course projection based on enrollment data."""
    course = db.query(Course).filter(Course.id == course_id).first()
    if course is None:
        raise ValueError(f"Course {course_id} does not exist")

    aggregates = (
        db.query(
            func.count(Enrollment.id),
            func.sum(Enrollment.progress),
            func.avg(Enrollment.grade),
            func.sum(Enrollment.total_time_spent),
            func.sum(
                case((Enrollment.status == EnrollmentStatus.COMPLETED, 1), else_=0)
            ),
        )
        .filter(Enrollment.course_id == course_id)
        .one()
    )

    enrolled_count = aggregates[0] or 0
    total_progress = aggregates[1] or 0.0
    avg_grade = aggregates[2]
    total_time_spent = aggregates[3] or 0
    completed_count = aggregates[4] or 0
    avg_progress = (total_progress / enrolled_count) if enrolled_count else 0.0

    projection = (
        db.query(CourseProjection)
        .filter(CourseProjection.course_id == course_id)
        .one_or_none()
    )

    if projection is None:
        projection = CourseProjection(course_id=course.id, title=course.title)
        db.add(projection)

    projection.title = course.title
    projection.enrolled_count = enrolled_count
    projection.completed_count = completed_count
    projection.avg_progress = avg_progress
    projection.avg_grade = avg_grade
    projection.total_time_spent = total_time_spent

    db.flush()
    return projection

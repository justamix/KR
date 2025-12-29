"""Query handlers access precomputed read models."""
from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models import CourseProjection, Student
from app.schemas import ModelingSummary
from app.services.metrics import aggregate_metrics, summarize_modeling
from app.services.projections import refresh_course_projection


def get_course_stats(db: Session, course_id: int) -> CourseProjection:
    projection = (
        db.query(CourseProjection)
        .filter(CourseProjection.course_id == course_id)
        .one_or_none()
    )
    if projection is None:
        projection = refresh_course_projection(db, course_id)
    return projection


def get_student_detail(db: Session, student_id: int) -> Student:
    student = db.query(Student).filter(Student.id == student_id).one()
    # relationships are lazy loaded; just return the ORM object
    return student


def get_operation_statistics(db: Session, limit: Optional[int] = None):
    return aggregate_metrics(db, limit=limit)


def get_modeling_summary(db: Session, sample_size: int) -> ModelingSummary:
    data = summarize_modeling(db, sample_size)
    return ModelingSummary(**data)

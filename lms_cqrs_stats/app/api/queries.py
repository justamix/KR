"""FastAPI router serving query endpoints."""
from __future__ import annotations

from time import perf_counter

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import NoResultFound
from sqlalchemy.orm import Session

from app.config import get_settings
from app.cqrs import queries
from app.database import get_db
from app.models import OperationType
from app.schemas import (
    CourseStats,
    ModelingSummary,
    OperationStats,
    StudentDetail,
    StudentEnrollmentView,
)
from app.services.metrics import log_operation

router = APIRouter(prefix="/queries", tags=["queries"])
settings = get_settings()


def _run_query(db: Session, *, name: str, payload_size: int, handler):
    start = perf_counter()
    try:
        result = handler()
    except NoResultFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    duration = (perf_counter() - start) * 1000
    log_operation(
        db,
        operation_type=OperationType.QUERY,
        name=name,
        duration_ms=duration,
        payload_size=payload_size,
    )
    db.commit()
    return result


@router.get("/courses/{course_id}", response_model=CourseStats)
def course_stats(course_id: int, db: Session = Depends(get_db)):
    projection = _run_query(
        db,
        name="course_stats",
        payload_size=0,
        handler=lambda: queries.get_course_stats(db, course_id),
    )
    return projection


@router.get("/students/{student_id}", response_model=StudentDetail)
def student_detail(student_id: int, db: Session = Depends(get_db)):
    student = _run_query(
        db,
        name="student_detail",
        payload_size=0,
        handler=lambda: queries.get_student_detail(db, student_id),
    )
    enrollments = [
        StudentEnrollmentView(
            course_id=enrollment.course_id,
            course_title=enrollment.course.title,
            status=enrollment.status,
            progress=enrollment.progress,
            grade=enrollment.grade,
            total_time_spent=enrollment.total_time_spent,
            last_activity=enrollment.last_activity,
        )
        for enrollment in student.enrollments
    ]
    return StudentDetail(
        id=student.id,
        full_name=student.full_name,
        focus_area=student.focus_area,
        enrollments=enrollments,
    )


@router.get("/operations", response_model=list[OperationStats])
def operation_stats(limit: Optional[int] = None, db: Session = Depends(get_db)):
    rows = _run_query(
        db,
        name="operation_stats",
        payload_size=0,
        handler=lambda: queries.get_operation_statistics(db, limit),
    )
    return [
        OperationStats(
            operation_type=row[0],
            operation_name=row[1],
            total_calls=row[2],
            avg_duration_ms=row[3],
            min_duration_ms=row[4],
            max_duration_ms=row[5],
        )
        for row in rows
    ]


@router.get("/modeling-summary", response_model=ModelingSummary)
def modeling_summary(db: Session = Depends(get_db)):
    summary = _run_query(
        db,
        name="modeling_summary",
        payload_size=0,
        handler=lambda: queries.get_modeling_summary(
            db, sample_size=settings.stats_sample_size
        ),
    )
    return summary

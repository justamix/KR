"""Command handlers mutate the write model."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.models import Course, Enrollment, EnrollmentStatus, ProgressEvent, Student
from app.schemas import (
    CourseCreate,
    EnrollmentCreate,
    EnrollmentStatusUpdate,
    ProgressEventCreate,
    StudentCreate,
)
from app.services.projections import refresh_course_projection


def create_student(db: Session, payload: StudentCreate) -> Student:
    student = Student(full_name=payload.full_name, focus_area=payload.focus_area)
    db.add(student)
    db.flush()
    return student


def create_course(db: Session, payload: CourseCreate) -> Course:
    course = Course(title=payload.title, complexity=payload.complexity)
    db.add(course)
    db.flush()
    refresh_course_projection(db, course.id)
    return course


def enroll_student(db: Session, payload: EnrollmentCreate) -> Enrollment:
    enrollment = Enrollment(
        student_id=payload.student_id,
        course_id=payload.course_id,
    )
    db.add(enrollment)
    db.flush()
    refresh_course_projection(db, enrollment.course_id)
    return enrollment


def record_progress_event(db: Session, payload: ProgressEventCreate) -> Enrollment:
    enrollment = db.query(Enrollment).filter(Enrollment.id == payload.enrollment_id).one()

    event = ProgressEvent(
        enrollment_id=enrollment.id,
        event_type=payload.event_type,
        score=payload.score,
        time_spent=payload.time_spent,
        notes=payload.notes,
    )
    db.add(event)

    enrollment.progress = min(100.0, enrollment.progress + payload.progress_delta)
    enrollment.total_time_spent += payload.time_spent
    enrollment.last_activity = datetime.utcnow()
    if payload.grade is not None:
        enrollment.grade = payload.grade
    elif payload.score is not None:
        enrollment.grade = payload.score
    if payload.mark_completed:
        enrollment.status = EnrollmentStatus.COMPLETED

    db.flush()
    refresh_course_projection(db, enrollment.course_id)
    return enrollment


def update_enrollment_status(db: Session, payload: EnrollmentStatusUpdate) -> Enrollment:
    enrollment = db.query(Enrollment).filter(Enrollment.id == payload.enrollment_id).one()
    enrollment.status = payload.status
    enrollment.last_activity = datetime.utcnow()

    db.flush()
    refresh_course_projection(db, enrollment.course_id)
    return enrollment

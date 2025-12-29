"""FastAPI router for command endpoints."""
from __future__ import annotations

from time import perf_counter

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import NoResultFound
from sqlalchemy.orm import Session

from app.cqrs import commands
from app.database import get_db
from app.models import OperationType
from app.schemas import (
    CourseCreate,
    CourseRead,
    EnrollmentCreate,
    EnrollmentRead,
    EnrollmentStatusUpdate,
    ProgressEventCreate,
    StudentCreate,
    StudentRead,
)
from app.services.metrics import log_operation

router = APIRouter(prefix="/commands", tags=["commands"])


def _payload_size(payload) -> int:
    if hasattr(payload, "model_dump_json"):
        raw = payload.model_dump_json()
    elif hasattr(payload, "json"):
        raw = payload.json()
    else:
        raw = str(payload)
    return len(raw)


def _run_command(
    db: Session,
    *,
    name: str,
    payload_size: int,
    handler,
):
    start = perf_counter()
    try:
        result = handler()
        duration = (perf_counter() - start) * 1000
        log_operation(
            db,
            operation_type=OperationType.COMMAND,
            name=name,
            duration_ms=duration,
            payload_size=payload_size,
        )
        db.commit()
        if hasattr(result, "__dict__"):
            db.refresh(result)
        return result
    except NoResultFound as exc:
        db.rollback()
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise


@router.post("/students", response_model=StudentRead)
def create_student(payload: StudentCreate, db: Session = Depends(get_db)):
    student = _run_command(
        db,
        name="create_student",
        payload_size=_payload_size(payload),
        handler=lambda: commands.create_student(db, payload),
    )
    return student


@router.post("/courses", response_model=CourseRead)
def create_course(payload: CourseCreate, db: Session = Depends(get_db)):
    course = _run_command(
        db,
        name="create_course",
        payload_size=_payload_size(payload),
        handler=lambda: commands.create_course(db, payload),
    )
    return course


@router.post("/enrollments", response_model=EnrollmentRead)
def enroll_student(payload: EnrollmentCreate, db: Session = Depends(get_db)):
    enrollment = _run_command(
        db,
        name="enroll_student",
        payload_size=_payload_size(payload),
        handler=lambda: commands.enroll_student(db, payload),
    )
    return enrollment


@router.post("/progress-events", response_model=EnrollmentRead)
def record_progress(payload: ProgressEventCreate, db: Session = Depends(get_db)):
    enrollment = _run_command(
        db,
        name="record_progress",
        payload_size=_payload_size(payload),
        handler=lambda: commands.record_progress_event(db, payload),
    )
    return enrollment


@router.post("/enrollment-status", response_model=EnrollmentRead)
def update_status(payload: EnrollmentStatusUpdate, db: Session = Depends(get_db)):
    enrollment = _run_command(
        db,
        name="update_enrollment_status",
        payload_size=_payload_size(payload),
        handler=lambda: commands.update_enrollment_status(db, payload),
    )
    return enrollment

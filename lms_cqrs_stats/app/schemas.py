"""Pydantic schemas for API IO."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, conint, confloat

from app.models import EnrollmentStatus, OperationType, ProgressEventType


# Command payloads -----------------------------------------------------------


class StudentCreate(BaseModel):
    full_name: str = Field(..., max_length=255)
    focus_area: str = Field(..., max_length=100)


class CourseCreate(BaseModel):
    title: str = Field(..., max_length=255)
    complexity: conint(ge=1, le=5) = 1


class EnrollmentCreate(BaseModel):
    student_id: int
    course_id: int


class ProgressEventCreate(BaseModel):
    enrollment_id: int
    event_type: ProgressEventType
    progress_delta: confloat(ge=0.0, le=100.0)
    time_spent: conint(ge=0) = 0
    score: Optional[confloat(ge=0.0, le=100.0)] = None
    notes: Optional[str] = None
    mark_completed: bool = False
    grade: Optional[confloat(ge=0.0, le=100.0)] = None


class EnrollmentStatusUpdate(BaseModel):
    enrollment_id: int
    status: EnrollmentStatus


class StudentRead(BaseModel):
    id: int
    full_name: str
    focus_area: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CourseRead(BaseModel):
    id: int
    title: str
    complexity: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EnrollmentRead(BaseModel):
    id: int
    student_id: int
    course_id: int
    status: EnrollmentStatus
    progress: float
    grade: Optional[float]
    total_time_spent: int
    last_activity: datetime

    model_config = ConfigDict(from_attributes=True)


# Query payloads -------------------------------------------------------------


class CourseStats(BaseModel):
    course_id: int
    title: str
    enrolled_count: int
    completed_count: int
    avg_progress: float
    avg_grade: Optional[float]
    total_time_spent: int
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StudentEnrollmentView(BaseModel):
    course_id: int
    course_title: str
    status: EnrollmentStatus
    progress: float
    grade: Optional[float]
    total_time_spent: int
    last_activity: datetime

    model_config = ConfigDict(from_attributes=True)


class StudentDetail(BaseModel):
    id: int
    full_name: str
    focus_area: str
    enrollments: List[StudentEnrollmentView]

    model_config = ConfigDict(from_attributes=True)


class OperationStats(BaseModel):
    operation_type: OperationType
    operation_name: str
    total_calls: int
    avg_duration_ms: float
    min_duration_ms: float
    max_duration_ms: float


class ModelingSummary(BaseModel):
    sample_size: int
    total_commands: int
    total_queries: int
    slowest_operation: Optional[str]
    fastest_operation: Optional[str]

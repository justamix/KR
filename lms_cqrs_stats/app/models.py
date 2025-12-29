"""ORM models backing the CQRS sample."""
from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship

from app.database import Base


class EnrollmentStatus(str, enum.Enum):
    ENROLLED = "enrolled"
    COMPLETED = "completed"
    DROPPED = "dropped"


class ProgressEventType(str, enum.Enum):
    LESSON_COMPLETED = "lesson_completed"
    QUIZ_ATTEMPT = "quiz_attempt"
    PROJECT_SUBMISSION = "project_submission"


class OperationType(str, enum.Enum):
    COMMAND = "command"
    QUERY = "query"


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True)
    full_name = Column(String(255), nullable=False)
    focus_area = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=func.now(), nullable=False)

    enrollments = relationship("Enrollment", back_populates="student", cascade="all, delete-orphan")


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False, unique=True)
    complexity = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime, default=func.now(), nullable=False)

    enrollments = relationship("Enrollment", back_populates="course", cascade="all, delete-orphan")
    projections = relationship("CourseProjection", back_populates="course", cascade="all, delete-orphan")


class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint("student_id", "course_id", name="uix_student_course"),
    )

    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    status = Column(Enum(EnrollmentStatus), default=EnrollmentStatus.ENROLLED, nullable=False)
    progress = Column(Float, default=0.0, nullable=False)
    grade = Column(Float, nullable=True)
    total_time_spent = Column(Integer, default=0, nullable=False)
    last_activity = Column(DateTime, default=func.now(), nullable=False)

    student = relationship("Student", back_populates="enrollments")
    course = relationship("Course", back_populates="enrollments")
    progress_events = relationship(
        "ProgressEvent",
        back_populates="enrollment",
        cascade="all, delete-orphan",
        order_by="desc(ProgressEvent.created_at)",
    )


class ProgressEvent(Base):
    __tablename__ = "progress_events"

    id = Column(Integer, primary_key=True)
    enrollment_id = Column(Integer, ForeignKey("enrollments.id", ondelete="CASCADE"), nullable=False)
    event_type = Column(Enum(ProgressEventType), nullable=False)
    score = Column(Float, nullable=True)
    time_spent = Column(Integer, default=0, nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)

    enrollment = relationship("Enrollment", back_populates="progress_events")


class CourseProjection(Base):
    __tablename__ = "course_projections"

    id = Column(Integer, primary_key=True)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="CASCADE"), unique=True, nullable=False)
    title = Column(String(255), nullable=False)
    enrolled_count = Column(Integer, default=0, nullable=False)
    completed_count = Column(Integer, default=0, nullable=False)
    avg_progress = Column(Float, default=0.0, nullable=False)
    avg_grade = Column(Float, nullable=True)
    total_time_spent = Column(Integer, default=0, nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)

    course = relationship("Course", back_populates="projections")


class OperationLog(Base):
    __tablename__ = "operation_logs"

    id = Column(Integer, primary_key=True)
    operation_type = Column(Enum(OperationType), nullable=False)
    name = Column(String(100), nullable=False)
    duration_ms = Column(Float, nullable=False)
    payload_size = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=func.now(), nullable=False)

"""Operation logging utilities for CQRS instrumentation."""
from __future__ import annotations

from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import OperationLog, OperationType


def log_operation(
    db: Session,
    *,
    operation_type: OperationType,
    name: str,
    duration_ms: float,
    payload_size: int,
) -> OperationLog:
    record = OperationLog(
        operation_type=operation_type,
        name=name,
        duration_ms=duration_ms,
        payload_size=payload_size,
    )
    db.add(record)
    db.flush()
    return record


def aggregate_metrics(db: Session, limit: Optional[int] = None):
    query = (
        db.query(
            OperationLog.operation_type,
            OperationLog.name,
            func.count(OperationLog.id),
            func.avg(OperationLog.duration_ms),
            func.min(OperationLog.duration_ms),
            func.max(OperationLog.duration_ms),
        )
        .group_by(OperationLog.operation_type, OperationLog.name)
        .order_by(func.max(OperationLog.created_at).desc())
    )
    if limit:
        query = query.limit(limit)
    return query.all()


def summarize_modeling(db: Session, sample_size: int) -> dict:
    """Return high-level modeling stats helpful for documentation."""
    total = db.query(func.count(OperationLog.id)).scalar() or 0
    commands = (
        db.query(func.count(OperationLog.id))
        .filter(OperationLog.operation_type == OperationType.COMMAND)
        .scalar()
        or 0
    )
    queries = total - commands

    fastest = (
        db.query(OperationLog)
        .order_by(OperationLog.duration_ms.asc())
        .limit(1)
        .first()
    )
    slowest = (
        db.query(OperationLog)
        .order_by(OperationLog.duration_ms.desc())
        .limit(1)
        .first()
    )

    return {
        "sample_size": min(total, sample_size),
        "total_commands": commands,
        "total_queries": queries,
        "fastest_operation": f"{fastest.name} ({fastest.duration_ms:.2f} ms)" if fastest else None,
        "slowest_operation": f"{slowest.name} ({slowest.duration_ms:.2f} ms)" if slowest else None,
    }

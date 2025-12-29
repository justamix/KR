"""Populate the CQRS model with synthetic data and collect statistics.

Usage::

    python scripts/simulate_activity.py --students 30 --courses 5 --events 200
"""
from __future__ import annotations

import argparse
import random
from pathlib import Path

import pandas as pd

# Local imports happen lazily so CLI flags such as --reset-db can run before
def load_app():
    from app.database import Base, engine
    from app.main import create_app

    Base.metadata.create_all(bind=engine)
    return create_app()


def reset_database():
    from app.database import Base, engine

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def simulate(args):
    if args.reset_db:
        reset_database()

    app = load_app()
    from fastapi.testclient import TestClient

    client = TestClient(app)

    courses = []
    for idx in range(args.courses):
        payload = {
            "title": f"Course {idx + 1}",
            "complexity": random.randint(1, 5),
        }
        resp = client.post("/commands/courses", json=payload)
        resp.raise_for_status()
        courses.append(resp.json())

    students = []
    for idx in range(args.students):
        payload = {
            "full_name": f"Student {idx + 1}",
            "focus_area": random.choice(["python", "data", "ml", "backend"]),
        }
        resp = client.post("/commands/students", json=payload)
        resp.raise_for_status()
        students.append(resp.json())

    enrollments = []
    for student in students:
        picked_courses = random.sample(courses, k=random.randint(1, min(3, len(courses))))
        for course in picked_courses:
            payload = {"student_id": student["id"], "course_id": course["id"]}
            resp = client.post("/commands/enrollments", json=payload)
            resp.raise_for_status()
            enrollments.append(resp.json())

    event_templates = [
        ("lesson_completed", 5, (5, 20)),
        ("quiz_attempt", 10, (10, 30)),
        ("project_submission", 15, (30, 120)),
    ]

    for _ in range(args.events):
        enrollment = random.choice(enrollments)
        template = random.choice(event_templates)
        payload = {
            "enrollment_id": enrollment["id"],
            "event_type": template[0],
            "progress_delta": max(1.0, random.gauss(template[1], 3)),
            "time_spent": random.randint(*template[2]),
            "score": random.uniform(60, 100),
            "mark_completed": random.random() > 0.9,
        }
        resp = client.post("/commands/progress-events", json=payload)
        resp.raise_for_status()

        # trigger read workload as well
        if random.random() > 0.5:
            client.get(f"/queries/courses/{enrollment['course_id']}")
        if random.random() > 0.7:
            client.get(f"/queries/students/{enrollment['student_id']}")

    course_stats = []
    for course in courses:
        stats = client.get(f"/queries/courses/{course['id']}")
        stats.raise_for_status()
        course_stats.append(stats.json())

    operation_stats = client.get("/queries/operations")
    operation_stats.raise_for_status()
    ops = operation_stats.json()

    modeling_summary_resp = client.get("/queries/modeling-summary")
    modeling_summary_resp.raise_for_status()
    modeling_summary = modeling_summary_resp.json()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(course_stats).to_csv(output_dir / "course_stats.csv", index=False)
    pd.DataFrame(ops).to_csv(output_dir / "operation_stats.csv", index=False)

    summary_path = output_dir / "modeling_summary.txt"
    with summary_path.open("w", encoding="utf-8") as fh:
        for key, value in modeling_summary.items():
            fh.write(f"{key}: {value}\n")

    print(f"Saved course statistics to {output_dir / 'course_stats.csv'}")
    print(f"Saved operation statistics to {output_dir / 'operation_stats.csv'}")
    print(f"Modeling summary: {modeling_summary}")


def parse_args():
    parser = argparse.ArgumentParser(description="Simulate CQRS workload for LMS")
    parser.add_argument("--students", type=int, default=25, help="Number of students")
    parser.add_argument("--courses", type=int, default=5, help="Number of courses")
    parser.add_argument(
        "--events", type=int, default=200, help="Number of progress events to generate"
    )
    parser.add_argument(
        "--output-dir",
        default="data",
        help="Directory where CSV reports will be written",
    )
    parser.add_argument(
        "--reset-db",
        action="store_true",
        help="Drop and recreate database before the simulation",
    )
    return parser.parse_args()


if __name__ == "__main__":
    simulate(parse_args())

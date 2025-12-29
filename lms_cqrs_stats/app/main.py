"""FastAPI application entry point."""
from __future__ import annotations

from fastapi import FastAPI

from app.api import commands, queries
from app.database import Base, engine

Base.metadata.create_all(bind=engine)


def create_app() -> FastAPI:
    app = FastAPI(title="LMS CQRS Stats")
    app.include_router(commands.router)
    app.include_router(queries.router)

    @app.get("/")
    def healthcheck():
        return {
            "service": "lms-cqrs-stats",
            "commands": "/commands",
            "queries": "/queries",
        }

    return app


app = create_app()

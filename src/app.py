import sqlite3
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel

from src.core.db import DatabaseProvider, SQLiteDatabase
from src.features.reminders.router import router as reminders_router


class HealthResponse(BaseModel):
    status: str = "ok"


def create_app(db: DatabaseProvider[sqlite3.Connection] | None = None) -> FastAPI:
    database = db if db is not None else SQLiteDatabase()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
        database.connect()
        app.state.db = database
        try:
            yield
        finally:
            database.disconnect()

    app = FastAPI(title="Appointment Reminder Notification Service", lifespan=lifespan)
    app.include_router(reminders_router)

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse()

    return app

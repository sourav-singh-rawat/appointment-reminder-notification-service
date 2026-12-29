from fastapi import FastAPI
from pydantic import BaseModel

from src.features.reminders.router import router as reminders_router


class HealthResponse(BaseModel):
    status: str = "ok"


def create_app() -> FastAPI:
    app = FastAPI(title="Appointment Notification API")
    app.include_router(reminders_router)

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse()

    return app

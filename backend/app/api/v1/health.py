from typing import Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_session

router = APIRouter(prefix="/api/v1/health", tags=["Health"])


class Health(BaseModel):
    status: Literal["ok"] = "ok"
    service: Literal["pusaka-dairy-api"] = "pusaka-dairy-api"
    version: str


class Readiness(BaseModel):
    status: Literal["ready", "not_ready"]
    database: Literal["ready", "not_configured", "unavailable"]


@router.get("")
def health(request: Request) -> Health:
    return Health(version=request.app.version)


@router.get("/ready", responses={503: {"model": Readiness, "description": "Database not ready"}})
def readiness(response: Response, session: Session | None = Depends(get_session)) -> Readiness:
    if session is None:
        response.status_code = 503
        return Readiness(status="not_ready", database="not_configured")
    try:
        if session.get_bind().dialect.name == "postgresql":
            # Transaction-local so the pooled connection retains no probe settings.
            session.execute(text("SET LOCAL statement_timeout = '2s'"))
        if session.scalar(text("SELECT 1")) == 1:
            return Readiness(status="ready", database="ready")
    except SQLAlchemyError:
        # Driver errors may include connection details. Return only the state.
        pass
    response.status_code = 503
    return Readiness(status="not_ready", database="unavailable")

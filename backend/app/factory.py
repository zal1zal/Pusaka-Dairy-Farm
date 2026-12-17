from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import sessionmaker

from app.api.v1.router import router
from app.core.config import Settings
from app.core.database import build_engine
from app.core.exceptions import register_handlers


def create_app(settings: Settings) -> FastAPI:
    @asynccontextmanager
    async def lifespan(application: FastAPI):
        engine = build_engine(settings) if settings.database_url else None
        application.state.session_factory = sessionmaker(engine) if engine is not None else None
        try:
            yield
        finally:
            if engine is not None:
                engine.dispose()

    application = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
    application.state.chat_gemini_api_key = settings.chat_gemini_api_key
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    register_handlers(application)
    application.include_router(router)
    return application

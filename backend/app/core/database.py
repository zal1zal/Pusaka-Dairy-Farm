from collections.abc import Iterator

from fastapi import Request
from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import Session

from app.core.config import Settings


def postgres_url(settings: Settings) -> URL:
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is not configured")
    url = make_url(settings.database_url.get_secret_value())
    return url.set(drivername="postgresql+psycopg").update_query_dict(
        {"sslmode": url.query.get("sslmode", "require")}
    )


def build_engine(settings: Settings) -> Engine:
    return create_engine(
        postgres_url(settings),
        connect_args={"connect_timeout": 4},
        pool_pre_ping=True,
        pool_size=3,
        max_overflow=2,
        pool_timeout=4,
        hide_parameters=True,
    )


def get_session(request: Request) -> Iterator[Session | None]:
    factory = request.app.state.session_factory
    if factory is None:
        yield None
        return
    with factory() as session:
        yield session

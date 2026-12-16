from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import Settings
from app.core.database import postgres_url
from app.models.base import Base
from app.models import product  # noqa: F401 — register catalog metadata

url = postgres_url(Settings())
target_metadata = Base.metadata

if context.is_offline_mode():
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url, poolclass=pool.NullPool, connect_args={"connect_timeout": 4})
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()

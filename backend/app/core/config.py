from pathlib import Path
from typing import Literal

from pydantic import HttpUrl, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    app_name: str = "Pusaka Dairy Farm API"
    app_env: Literal["development", "test", "production"] = "development"
    debug: bool = False
    database_url: SecretStr | None = None
    chat_gemini_api_key: SecretStr | None = None
    cors_origins: list[str] = ["http://localhost:3000"]

    @field_validator("database_url")
    @classmethod
    def validate_database(cls, value: SecretStr | None) -> SecretStr | None:
        if not value or not value.get_secret_value().strip():
            return None
        try:
            url = make_url(value.get_secret_value())
        except (ArgumentError, ValueError):
            raise ValueError("Invalid DATABASE_URL") from None
        if url.drivername not in {"postgresql", "postgres", "postgresql+psycopg"} or not url.host or not url.database:
            raise ValueError("A PostgreSQL host and database are required")
        if url.query.get("sslmode", "require") not in {"require", "verify-ca", "verify-full"}:
            raise ValueError("PostgreSQL TLS is required")
        return value

    @field_validator("cors_origins")
    @classmethod
    def validate_origins(cls, origins: list[str]) -> list[str]:
        result = []
        for origin in origins:
            url = HttpUrl(origin)
            if (url.path != "/" or url.query is not None or url.fragment is not None
                    or url.username or url.password or "*" in origin):
                raise ValueError("Use exact HTTP origins without paths or credentials")
            result.append(str(url).rstrip("/"))
        return result

    @model_validator(mode="after")
    def secure_production(self):
        if self.app_env == "production":
            if not self.database_url or self.debug:
                raise ValueError("Production requires DATABASE_URL and DEBUG=false")
            if not self.cors_origins or not all(o.startswith("https://") for o in self.cors_origins):
                raise ValueError("Production requires explicit HTTPS origins")
        return self


def api_settings(backend: Path = BACKEND_DIR) -> Settings:
    """Only the web API follows the Neon CLI checkout. Alembic uses Settings directly."""
    root = backend.parent
    neon_env = root / ".env" if (root / ".env").is_file() else root / ".env.local"
    return Settings(_env_file=(neon_env, backend / ".env"))

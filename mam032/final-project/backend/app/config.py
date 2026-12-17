import secrets

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://fixmyuser:fixmypass@db:5432/fixmycampus"
    ML_SERVICE_URL: str = "http://ml:8001"

    # Without an explicit key, demo sessions end when the process restarts.
    SECRET_KEY: str = Field(default_factory=lambda: secrets.token_urlsafe(48), min_length=32)
    TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    # Created automatically on the first start if it does not exist yet.
    ADMIN_EMAIL: str = "admin@fixmycampus.edu"
    ADMIN_PASSWORD: str | None = Field(default=None, min_length=8)
    ADMIN_NAME: str = "Campus Admin"

    # Comma separated list. Defaults cover the nginx frontend on :80, the Vite
    # dev server on :5173 and the 127.0.0.1 variants of both.
    CORS_ORIGINS: str = (
        "http://localhost,http://127.0.0.1,"
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:3000,http://127.0.0.1:3000"
    )

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()

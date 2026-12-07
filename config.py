from pathlib import Path
from typing import Literal, Self

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    """Application settings loaded from the environment or a local .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    MODEL_ARTIFACTS_DIR: Path = Path("data/models")
    LOGS: Path = Path("data/logs")
    TRITON_SERVER_URL: str = "http://triton:8000"

    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: SecretStr
    POSTGRES_SERVER: str = "db"
    POSTGRES_DB: str = "ugc_moderation"
    POSTGRES_PORT: int = 5432

    ENVIRONMENT: Literal["production", "test", "developer"] = "production"
    AUTH_TOKEN: SecretStr = SecretStr("")

    @property
    def DATABASE_URL(self) -> SecretStr:
        """Build the async PostgreSQL connection URL."""
        url = URL.create(
            "postgresql+asyncpg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD.get_secret_value(),
            host=self.POSTGRES_SERVER,
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
        )
        return SecretStr(url.render_as_string(hide_password=False))

    @model_validator(mode="after")
    def require_auth_token(self) -> Self:
        """Require a configured token in production."""
        if (
            self.ENVIRONMENT == "production"
            and not self.AUTH_TOKEN.get_secret_value().strip()
        ):
            raise ValueError("AUTH_TOKEN is required in production")
        return self


settings = Settings()

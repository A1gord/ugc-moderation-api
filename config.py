from pathlib import Path

from pydantic import PositiveInt
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from the environment or a local .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    MODEL_ARTIFACTS_DIR: Path = Path("data/models")
    INFERENCE_THREADS: PositiveInt = 2
    LOGS: Path = Path("data/logs")


settings = Settings()

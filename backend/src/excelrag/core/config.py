from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]

# Absolute, so the repo-root `.env` loads whatever the working directory is
# (`uv run --directory backend` starts in backend/). In a container the path
# does not exist and real environment variables are used instead.
REPO_ROOT_ENV_FILE = Path(__file__).resolve().parents[4] / ".env"


class Settings(BaseSettings):
    """App config, read once from the environment (or `.env`) at startup."""

    model_config = SettingsConfigDict(env_file=REPO_ROOT_ENV_FILE, extra="ignore")

    # SecretStr so the password never appears in logs or reprs.
    database_url: SecretStr
    env: Literal["dev", "test", "prod"] = "dev"
    log_level: LogLevel = "INFO"

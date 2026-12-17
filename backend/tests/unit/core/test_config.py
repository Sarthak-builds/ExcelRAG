from pathlib import Path

import pytest
from pydantic import ValidationError

from excelrag.core.config import Settings


def test_settings_load_from_env_when_env_vars_set(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db:5432/excelrag")
    monkeypatch.setenv("ENV", "test")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")

    settings = Settings(_env_file=None)

    assert settings.database_url.get_secret_value() == "postgresql+psycopg://u:p@db:5432/excelrag"
    assert settings.env == "test"
    assert settings.log_level == "DEBUG"


def test_settings_fail_when_required_var_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValidationError, match="database_url"):
        Settings(_env_file=None)


def test_settings_env_file_is_repo_root_when_cwd_is_elsewhere(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)

    env_file = Path(str(Settings.model_config["env_file"]))

    assert env_file.is_absolute()
    assert env_file.name == ".env"
    assert (env_file.parent / "backend" / "pyproject.toml").is_file()


def test_settings_reject_default_jwt_secret_when_env_is_prod(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db:5432/excelrag")
    monkeypatch.setenv("ENV", "prod")
    monkeypatch.delenv("JWT_SECRET", raising=False)
    with pytest.raises(ValidationError, match="jwt_secret"):
        Settings(_env_file=None)


@pytest.mark.parametrize("budget", [199, 801])
def test_settings_reject_chunk_budget_outside_range(
    monkeypatch: pytest.MonkeyPatch, budget: int
) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db:5432/excelrag")
    monkeypatch.setenv("CHUNK_TOKEN_BUDGET", str(budget))
    with pytest.raises(ValidationError, match="chunk_token_budget"):
        Settings(_env_file=None)


def test_settings_treat_empty_api_key_as_no_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db:5432/excelrag")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    assert Settings(_env_file=None).anthropic_api_key is None


def test_settings_reject_default_jwt_secret_when_demo_mode_is_on(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Demo mode is for a public API: anyone who knows the public default secret could forge tokens.
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db:5432/excelrag")
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.delenv("JWT_SECRET", raising=False)
    with pytest.raises(ValidationError, match="jwt_secret"):
        Settings(_env_file=None)


def test_settings_accept_demo_mode_when_jwt_secret_is_set(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db:5432/excelrag")
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("JWT_SECRET", "a-long-random-secret-that-is-not-the-default-0123")
    assert Settings(_env_file=None).demo_mode is True

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from excelrag.core.paths import REPO_ROOT, TABLES_DIR

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]

# Absolute, so the repo-root `.env` loads whatever the working directory is
# (`uv run --directory backend` starts in backend/). In a container the path
# does not exist and real environment variables are used instead.
REPO_ROOT_ENV_FILE = REPO_ROOT / ".env"
_DEV_JWT_SECRET = "dev-only-secret-change-me-0123456789"  # noqa: S105 - public dev default; prod is blocked


class Settings(BaseSettings):
    """App config, read once from the environment (or `.env`) at startup."""

    model_config = SettingsConfigDict(env_file=REPO_ROOT_ENV_FILE, extra="ignore")

    # SecretStr so the password never appears in logs or reprs.
    database_url: SecretStr
    env: Literal["dev", "test", "prod"] = "dev"
    log_level: LogLevel = "INFO"

    embedding_model: str = "BAAI/bge-m3"
    embedding_dimensions: int = 1024
    model_cache_dir: Path | None = None  # bge-m3 is 2+ GB: point this at a drive with room
    chunk_token_budget: int = Field(default=400, ge=200, le=800)
    chunk_overlap_rows: int = Field(default=1, ge=0, le=3)
    rerank_model: str = "BAAI/bge-reranker-v2-m3"
    bm25_codes_boost: float = Field(default=3.0, gt=0)  # tuned in Phase 7
    retrieval_stage_size: int = Field(default=50, ge=1)
    retrieval_final_k: int = Field(default=5, ge=1)
    # A CPU needs more than 5 s for 50 candidates; a timeout makes search use the fused order.
    rerank_timeout_seconds: float = Field(default=5.0, gt=0)
    # The answer model. The key comes from the environment only and is never logged.
    llm_model: str = "claude-sonnet-5-5"
    llm_provider: Literal["anthropic", "google"] = "anthropic"  # one provider at a time
    anthropic_api_key: SecretStr | None = None
    google_api_key: SecretStr | None = None
    router_model: str | None = None  # a smaller model for routing; None = the answer model
    router_threshold: float = Field(default=0.7, ge=0, le=1)
    # τ: decline when the best source scores below it. None = off until the sweep (eval/sweeps.py)
    # has chosen a value on real data. The scale is the reranker score.
    decline_threshold: float | None = None
    thread_ttl_days: int = 30  # a thread with no new turn for this long is deleted (purge-threads)
    mcp_public_url: str = "http://127.0.0.1:8765"  # where MCP clients reach the HTTP server
    plan_enabled: bool = False  # a plan step before SQL; off until ablation A5 shows it helps
    # LLM middleware (llm/middleware/stack.py). A backup model is optional.
    llm_fallback_model: str | None = None
    llm_retry_attempts: int = Field(default=3, ge=1, le=6)
    llm_max_calls: int = Field(default=10_000, ge=1)
    llm_max_tokens: int = Field(default=5_000_000, ge=1)
    pii_mode: Literal["off", "flag", "mask"] = "flag"
    sql_timeout_seconds: float = Field(default=5.0, gt=0)
    sql_memory_limit: str = "512MB"
    sql_max_rows: int = Field(default=1000, ge=1)
    # Tracing: spans leave the process only when an OTLP endpoint is set (for example Langfuse).
    # Question and prompt text stays out of spans unless `trace_content` is on (then redacted).
    otel_exporter_otlp_endpoint: str | None = None
    trace_console: bool = False
    trace_content: bool = False
    upload_dir: Path = REPO_ROOT / "data" / "uploads"
    tables_dir: Path = TABLES_DIR
    # Dev-only token signing (ADR-0006). `prod` must set its own.
    jwt_secret: SecretStr = SecretStr(_DEV_JWT_SECRET)
    # Public demo: the login ignores the request body and signs one fixed identity (ADR-0006).
    demo_mode: bool = False
    demo_login_limit_per_minute: int = Field(default=10, ge=1)  # per caller, demo mode only
    # Guest sandbox (ADR-0012): a visitor gets a private tenant that lives this long.
    guest_ttl_hours: int = Field(default=24, ge=1)
    guest_max_new_per_day: int = Field(default=200, ge=1)  # all callers together
    guest_max_files: int = Field(default=5, ge=1)  # distinct file names per guest
    guest_max_file_mb: int = Field(default=5, ge=1)
    guest_uploads_per_hour: int = Field(default=10, ge=1)  # per caller address
    guest_questions_per_hour: int = Field(default=60, ge=1)  # per guest; the demo user: per address

    @field_validator("anthropic_api_key", "google_api_key", mode="before")
    @classmethod
    def _empty_key_is_no_key(cls, value: object) -> object:
        return None if value == "" else value  # compose passes an empty string when unset

    @model_validator(mode="after")
    def _model_matches_provider(self) -> "Settings":
        # A Claude model id sent to Gemini is a setup mistake: fail at start, not at the first call.
        if self.llm_provider == "google" and self.llm_model.startswith("claude"):
            raise ValueError("LLM_PROVIDER=google needs LLM_MODEL set to a Gemini model id")
        return self

    @model_validator(mode="after")
    def _public_modes_need_own_jwt_secret(self) -> "Settings":
        # prod and demo mode face the internet; the public default secret lets anyone forge a token.
        public = self.env == "prod" or self.demo_mode
        if public and self.jwt_secret.get_secret_value() == _DEV_JWT_SECRET:
            raise ValueError("jwt_secret must be set when env is prod or demo_mode is on")
        return self

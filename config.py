from pydantic_settings import BaseSettings
from pydantic import Field
 
 
class Settings(BaseSettings):
    # ── App ──────────────────────────────────────────────────
    app_name: str = "order-notification-service"
    app_env: str = Field(default="development")   # development | production
    debug: bool = Field(default=False)
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
 
    # ── Database ─────────────────────────────────────────────
    # SQLite for dev/test. Swap to postgres+asyncpg for production.
    # e.g. postgresql+asyncpg://user:pass@host:5432/dbname
    database_url: str = Field(
        default="sqlite+aiosqlite:///./orders.db"
    )
 
    # ── Worker ───────────────────────────────────────────────
    worker_poll_interval_seconds: float = Field(default=1.0)
    max_delivery_attempts: int = Field(default=3)
 
    # Exponential backoff delays per attempt (seconds)
    # attempt 1 → wait 1s, attempt 2 → wait 5s, attempt 3 → wait 15s
    retry_backoff_seconds: list[int] = Field(default=[1, 5, 15])
 
    # ── Webhook delivery ─────────────────────────────────────
    webhook_timeout_seconds: float = Field(default=10.0)
 
    # ── Observability ────────────────────────────────────────
    log_level: str = Field(default="INFO")
 
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}
 
 
settings = Settings()
 
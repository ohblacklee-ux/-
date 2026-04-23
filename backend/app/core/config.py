from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "A股情绪雷达系统"
    api_prefix: str = "/api"
    app_debug: bool = Field(default=False, alias="APP_DEBUG")
    demo_mode: bool = Field(default=True, alias="DEMO_MODE")
    use_mock_data: bool = Field(default=True, alias="USE_MOCK_DATA")
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
        ]
    )

    database_url: str = Field(
        default="sqlite+aiosqlite:///./demo.db",
        alias="DATABASE_URL",
    )
    redis_url: str = Field(default="memory://local-demo", alias="REDIS_URL")

    market_fetch_interval_seconds: int = 3
    emotion_compute_interval_seconds: int = 5
    north_flow_interval_seconds: int = 60
    hot_topic_interval_seconds: int = 300

    exclude_new_stock_days: int = 15
    alert_cooldown_seconds: int = 300

    pushdeer_pushkey: str | None = Field(default=None, alias="PUSHDEER_PUSHKEY")
    bark_endpoint: str | None = Field(default=None, alias="BARK_ENDPOINT")
    wecom_webhook: str | None = Field(default=None, alias="WECOM_WEBHOOK")


@lru_cache
def get_settings() -> Settings:
    return Settings()

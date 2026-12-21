from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+asyncpg://deep@localhost:5432/dellivery_ndr"

    tms_base_url: str = "https://d2fx6o52qv8n2b.cloudfront.net"
    tms_api_key: str = ""
    tms_rate_limit_rpm: int = 26  # safe cushion below TMS hard limit of 30 RPM
    tms_timeout_seconds: float = 12.0
    tms_max_retries: int = 5

    enable_eval_hooks: bool = True
    enable_scheduler: bool = True
    poll_interval_seconds: int = 120
    reminder_delay_minutes: int = 15
    escalate_delay_minutes: int = 45

    llm_provider: str = "openrouter"  # gemini | openai | openrouter | none
    llm_api_key: str = ""
    llm_model: str = "openrouter/free"
    llm_usd_to_inr: float = 84.5
    llm_timeout_seconds: float = 15.0

    voice_provider: str = "mock"  # none | twilio | mock
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""

    enable_indiapost_fallback: bool = False
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    timezone: str = "Asia/Kolkata"
    ops_support_contact: str = "support@dellivery.example (9 AM – 9 PM IST)"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def normalized_database_url(self) -> str:
        url = self.database_url.strip()
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+asyncpg://", 1)
        if url.startswith("postgresql://") and "+asyncpg" not in url:
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()

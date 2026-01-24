from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv
from pathlib import Path

# Get the project root directory (3 levels up from this file)
PROJECT_ROOT = Path(__file__).parent.parent.parent

# Load .env file explicitly from project root
load_dotenv(PROJECT_ROOT / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_prefix="WATERMARK_",
        case_sensitive=False,
        extra="ignore"
    )

    port: int = 8000
    workers: int = 4
    log_level: str = "info"
    api_keys: str = ""
    max_file_size_mb: int = 50
    job_cache_ttl_hours: int = 1

    @property
    def api_keys_list(self) -> list[str]:
        return [k.strip() for k in self.api_keys.split(",") if k.strip()]


settings = Settings()

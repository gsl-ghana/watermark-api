from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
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

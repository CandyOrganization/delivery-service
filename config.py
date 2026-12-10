from functools import lru_cache
from urllib.parse import quote

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Service settings, loaded from environment variables or a local `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    db_host: str = "localhost"
    db_port: int = 5432
    db_user: str = "postgres"
    db_pass: SecretStr = SecretStr("")
    db_name: str = "delivery_db"

    service_host: str = "0.0.0.0"
    service_port: int = 8080

    user_service_base_url: str = "http://user-service:8080"
    order_service_base_url: str = "http://order-service:8080"
    service_http_timeout_seconds: float = 5.0

    @property
    def database_url(self) -> SecretStr:
        """Async SQLAlchemy URL used by the application (asyncpg)."""
        return SecretStr(self._url("postgresql+asyncpg"))

    @property
    def sync_database_url(self) -> SecretStr:
        """Synchronous SQLAlchemy URL used by Alembic (psycopg2)."""
        return SecretStr(self._url("postgresql+psycopg2"))

    def _url(self, driver: str) -> str:
        password = quote(self.db_pass.get_secret_value(), safe="")
        return (
            f"{driver}://{quote(self.db_user, safe='')}:{password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

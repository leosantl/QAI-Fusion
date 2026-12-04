from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    cors_allowed_origins: str = "http://localhost:3000"

    database_url: str = "postgresql+psycopg://qai_fusion:change-me@localhost:5432/qai_fusion"

    redis_url: str = "redis://localhost:6379/0"

    storage_backend: Literal["local", "minio"] = "local"
    storage_local_path: str = "./storage"
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "qai_fusion"
    minio_secret_key: str = "change-me"
    minio_bucket: str = "qai-fusion-artifacts"
    minio_secure: bool = False

    jwt_secret_key: str = "change-me-to-a-long-random-value"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    max_dataset_upload_mb: int = 50

    quantum_max_qubits: int = 20
    quantum_max_shots: int = 20000
    quantum_max_execution_seconds: int = 60

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

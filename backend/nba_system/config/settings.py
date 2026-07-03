from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    app_name: str = "NBA Banking System"
    app_version: str = "1.0.0"
    debug: bool = False

    dataset_dir: str = "dataset"

    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: Optional[str] = None
    redis_cache_ttl_seconds: int = 3600
    redis_socket_timeout: int = 3

    model_artifacts_dir: str = "models/artifacts"
    mlflow_tracking_uri: Optional[str] = None

    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_workers: int = 4
    api_max_requests: int = 1000
    api_request_timeout: int = 30
    cors_origins: str = "*"

    log_level: str = "INFO"
    log_format: str = "json"

    top_n_offers: int = 3
    nba_scoring_alpha: float = 1.0
    nba_fatigue_decay_days: int = 30
    nba_max_offers_per_period: int = 5
    nba_cooldown_days: int = 90
    nba_default_channel: str = "email"

    random_seed: int = 42
    test_size: float = 0.2
    validation_size: float = 0.1

    # PostgreSQL — additive persistence layer, does not replace CSV or Redis
    database_url: str = "postgresql://postgres:password@localhost:5432/nba_banking_system"

    # JWT Authentication — add-on layer only
    jwt_secret_key: str = "nba-banking-super-secret-jwt-key-change-in-production-2024"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    jwt_refresh_token_expire_days: int = 7

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


settings = Settings()

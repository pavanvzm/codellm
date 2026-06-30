"""
Configuration module for the Hermes-Mimo Integration Agent.

This module handles all configuration settings using pydantic-settings,
supporting environment variables and .env files.
"""

from functools import lru_cache
from typing import List, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application Settings
    app_name: str = "hermes-mimo-integration"
    app_env: str = "development"
    debug: bool = False
    log_level: str = "INFO"

    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4

    # Hermes Configuration
    hermes_api_url: str = "https://api.hermes.example.com"
    hermes_api_key: str = ""
    hermes_webhook_secret: str = ""

    # Mimo Configuration
    mimo_api_url: str = "https://api.mimo.example.com"
    mimo_api_key: str = ""
    mimo_webhook_secret: str = ""

    # OAuth 2.0 Configuration
    oauth_client_id: str = ""
    oauth_client_secret: str = ""
    jwt_secret_key: str = "super-secret-jwt-key-change-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Redis Configuration (Event Queue)
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: Optional[str] = None
    redis_db: int = 0

    # Database Configuration
    database_url: str = "postgresql://user:password@localhost:5432/integration_db"

    # Security
    encryption_key: str = "default-encryption-key-change-in-production"
    tls_cert_path: Optional[str] = None
    tls_key_path: Optional[str] = None

    # Rate Limiting
    rate_limit_requests: int = 1000
    rate_limit_window: int = 60  # seconds

    # Retry Configuration
    max_retries: int = 3
    retry_backoff_multiplier: float = 2.0
    retry_backoff_min: float = 1.0
    retry_backoff_max: float = 10.0

    # Monitoring
    prometheus_enabled: bool = True
    metrics_endpoint: str = "/api/v1/metrics"

    # CORS
    allowed_origins: str = "http://localhost:3000,http://localhost:8080"

    @property
    def allowed_origins_list(self) -> List[str]:
        """Parse allowed origins from comma-separated string."""
        return [origin.strip() for origin in self.allowed_origins.split(",")]

    @property
    def redis_url(self) -> str:
        """Construct Redis URL from configuration."""
        password_part = f":{self.redis_password}@" if self.redis_password else ""
        return f"redis://{password_part}{self.redis_host}:{self.redis_port}/{self.redis_db}"

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.app_env.lower() == "production"


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.

    Returns:
        Settings: Application settings instance.
    """
    return Settings()

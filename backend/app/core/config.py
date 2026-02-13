"""Application configuration settings"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""

    # API settings
    API_V1_PREFIX: str = "/api/v1"

    # CORS settings
    CORS_ORIGINS: list[str] = [
        "http://127.0.0.1:7788",
        "http://127.0.0.1:7789",
        "http://localhost:7788",
        "http://localhost:7789",
    ]

    # Database settings
    DATABASE_URL: str = "sqlite:///./iknow.db"
    DB_HOST: str | None = None
    DB_PORT: int = 5432
    DB_USER: str | None = None
    DB_PASSWORD: str | None = None
    DB_NAME: str | None = None

    # Server settings
    HOST: str = "0.0.0.0"
    PORT: int = 7777

    model_config = {"env_file": ".env", "case_sensitive": True}


settings = Settings()

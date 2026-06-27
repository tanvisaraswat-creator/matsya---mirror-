from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Matsya Mirror API"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/matsya"

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # JWT
    SECRET_KEY: str = "change-this-in-production-use-256-bit-random"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # AWS
    AWS_REGION: str = "ap-south-1"
    AWS_S3_BUCKET: str = "matsya-mirror-media"
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""

    # AI Engine
    AI_ENGINE_URL: str = "http://ai_engine:8001"
    FAL_AI_KEY: str = ""  # MVP: fal.ai API key

    # Rate Limiting
    RATE_LIMIT_TRYON_PER_HOUR: int = 10
    RATE_LIMIT_API_PER_MINUTE: int = 100

    # CORS
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "https://matsyafashion.com"]

    class Config:
        env_file = ".env"


settings = Settings()

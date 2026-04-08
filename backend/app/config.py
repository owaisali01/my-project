from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # AI Provider
    groq_api_key: str = ""

    # Database
    database_url: str = "postgresql://postgres:password@localhost:5432/menumaster"

    # Auth
    secret_key: str = "change-this-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 10080  # 7 days

    # File uploads
    upload_dir: str = "uploads"
    max_upload_size_mb: int = 10

    # AWS S3 (optional)
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_bucket_name: str = ""
    aws_region: str = "us-east-1"

    # Stripe (optional)
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    pro_plan_price_id: str = ""

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()

from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # General
    APP_NAME: str = "AIVORYX AI STUDIO"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"
    FRONTEND_URL: str = "http://localhost:3000"
    BACKEND_URL: str = "http://localhost:8000"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Security
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ENCRYPTION_KEY: str = ""
    RATE_LIMIT_PER_MINUTE: int = 120

    # Seed
    SEED_ADMIN_EMAIL: str = ""
    SEED_ADMIN_PASSWORD: str = ""
    SEED_ADMIN_NAME: str = "AIVORYX Super Admin"

    # Database
    DATABASE_URL: str = "sqlite:///./aivoryx_dev.db"

    # Google Gemini
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"

    # Google OAuth & Calendar
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/google/callback"
    GOOGLE_CALENDAR_REDIRECT_URI: str = "http://localhost:8000/api/v1/booking/google/callback"
    GOOGLE_CALENDAR_ID: str = "primary"

    # Email / SMTP
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@aivoryx.ai"
    SMTP_FROM_NAME: str = "AIVORYX AI STUDIO"
    SMTP_USE_TLS: bool = True

    # Cloudinary & Uploads
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""
    LOCAL_UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 15

    # n8n
    N8N_BASE_URL: str = ""
    N8N_WEBHOOK_SECRET: str = ""
    N8N_API_KEY: str = ""

    # WhatsApp
    WHATSAPP_BUSINESS_NUMBER: str = ""
    WHATSAPP_CLOUD_TOKEN: str = ""
    WHATSAPP_PHONE_NUMBER_ID: str = ""

    # Backups
    BACKUP_DIR: str = "./backups"
    BACKUP_RETENTION_DAYS: int = 14

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_postgres(self) -> bool:
        return self.DATABASE_URL.startswith("postgresql")

    def integration_status(self) -> dict:
        return {
            "database": {
                "configured": bool(self.DATABASE_URL),
                "engine": "postgresql" if self.is_postgres else "sqlite",
            },
            "gemini_ai": {
                "configured": bool(self.GEMINI_API_KEY),
                "model": self.GEMINI_MODEL,
                "required_env": ["GEMINI_API_KEY"],
            },
            "google_oauth": {
                "configured": bool(self.GOOGLE_CLIENT_ID and self.GOOGLE_CLIENT_SECRET),
                "required_env": ["GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"],
            },
            "google_calendar": {
                "configured": bool(self.GOOGLE_CLIENT_ID and self.GOOGLE_CLIENT_SECRET),
                "required_env": ["GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"],
            },
            "smtp_email": {
                "configured": bool(self.SMTP_HOST and self.SMTP_USER and self.SMTP_PASSWORD),
                "required_env": ["SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD"],
            },
            "cloudinary": {
                "configured": bool(
                    self.CLOUDINARY_CLOUD_NAME
                    and self.CLOUDINARY_API_KEY
                    and self.CLOUDINARY_API_SECRET
                ),
                "required_env": [
                    "CLOUDINARY_CLOUD_NAME",
                    "CLOUDINARY_API_KEY",
                    "CLOUDINARY_API_SECRET",
                ],
            },
            "n8n": {
                "configured": bool(self.N8N_BASE_URL and self.N8N_WEBHOOK_SECRET),
                "required_env": ["N8N_BASE_URL", "N8N_WEBHOOK_SECRET"],
            },
            "whatsapp": {
                "link_configured": bool(self.WHATSAPP_BUSINESS_NUMBER),
                "cloud_api_configured": bool(
                    self.WHATSAPP_CLOUD_TOKEN and self.WHATSAPP_PHONE_NUMBER_ID
                ),
                "required_env": [
                    "WHATSAPP_BUSINESS_NUMBER",
                    "WHATSAPP_CLOUD_TOKEN",
                    "WHATSAPP_PHONE_NUMBER_ID",
                ],
            },
        }


@lru_cache()
def get_settings() -> Settings:
    return Settings()

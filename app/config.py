from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # ── App ──
    APP_NAME: str = "CLM Backend"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production"

    # ── MongoDB (primary CRUD store) ──
    MONGO_URI: str = "mongodb://localhost:27017"
    MONGO_DB_NAME: str = "clm"

    # ── Elasticsearch (search & analytics) ──
    ELASTIC_URL: str = "http://localhost:9200"
    ELASTIC_USERNAME: Optional[str] = None
    ELASTIC_PASSWORD: Optional[str] = None
    ELASTIC_INDEX_PREFIX: str = "clm"

    # ── Redis (caching, sessions) ──
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── Auth / AD ──
    CLERK_SECRET_KEY: Optional[str] = None
    LDAP_SERVER: Optional[str] = None
    LDAP_BASE_DN: Optional[str] = None

    # ── AI ──
    OPENAI_API_KEY: Optional[str] = None
    AI_MODEL: str = "gpt-4"

    # ── File Storage ──
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE_MB: int = 50

    # ── CORS ──
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # AI
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # External APIs
    openweather_api_key: str = ""
    exchangerate_api_key: str = ""
    google_maps_api_key: str = ""
    google_maps_server_api_key: str = ""

    # Firebase
    firebase_credentials_path: str = ""
    firebase_project_id: str = ""

    # Auth & Database
    jwt_secret_key: str = "travelmate-ai-dev-secret-change-in-prod"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    database_url: str = "sqlite:///./travelmate.db"

    # Server
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"

    data_dir: Path = Path(__file__).resolve().parent.parent / "data"

    @property
    def maps_server_key(self) -> str:
        return (self.google_maps_server_api_key or self.google_maps_api_key).strip()

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    return settings

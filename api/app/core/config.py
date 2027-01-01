import secrets
from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "StudyNova API"
    app_env: str = "local"
    app_debug: bool = False
    # Signe les sessions. Sans valeur fournie, une clé aléatoire est créée à chaque
    # démarrage : rien n'est à deviner, mais tout le monde est déconnecté. À définir en ligne.
    secret_key: SecretStr = Field(
        default_factory=lambda: SecretStr(secrets.token_urlsafe(48)), min_length=32
    )
    session_minutes: int = Field(default=12 * 60, gt=0)
    # Cookie envoyé seulement en HTTPS. À désactiver uniquement en local.
    cookie_secure: bool = True
    api_v1_prefix: str = "/api/v1"
    database_url: str = Field(
        default="postgresql+psycopg://studynova:studynova_local_password@localhost:5432/studynova"
    )
    cors_origins: list[str] = ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()

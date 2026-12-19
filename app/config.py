from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    jwt_secret: str = "secretsecretsecretsecret"
    jwt_algorithm: str = "HS256"
    gateway_name: str = "Gate"
    debug: bool = True
    # local trsting
    local_disable_user_context_middleware: bool = True
    access_token_expire_sec: int = 60 * 15

    locations: str = "http://localhost:8000"
    auth: str = "http://localhost:8002"
    profile: str = "http://localhost:8003"
    service_id: str = "admin"
    service_token: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        secrets_dir="/run/secrets",
    )


settings = Settings()

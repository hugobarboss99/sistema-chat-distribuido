from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://chat:chat@postgres:5432/chatdb"
    jwt_secret: str = "super-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24  # 1 dia

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    mongo_url: str = "mongodb://mongo:27017"
    mongo_db: str = "chatdb"
    redis_url: str = "redis://redis:6379"
    jwt_secret: str = "super-secret-change-me"
    jwt_algorithm: str = "HS256"
    instance_id: str = "chat"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

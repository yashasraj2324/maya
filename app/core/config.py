from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    
    APP_NAME: str = "MAYA AI Assistant"
    APP_VERSION: str = "0.1.0"
    APP_DESCRIPTION: str = "FastApi backend for maya"
    DEBUG: bool = True
    DATABASE_URL: str = "postgresql+asyncpg://postgres:password@localhost:5432/maya"
    OPENAI_API_KEY: str = ""
    SARVAM_API_KEY: str = ""
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8",extra="ignore")
    
settings = Settings()    
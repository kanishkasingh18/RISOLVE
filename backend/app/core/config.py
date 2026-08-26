import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "RISOLVE API"
    VERSION: str = "0.1.0"
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./risolve.db")
    
    # LLM Settings (for future)
    LLM_API_KEY: str | None = os.getenv("LLM_API_KEY")
    LLM_MODEL: str | None = os.getenv("LLM_MODEL")

    class Config:
        env_file = ".env"

settings = Settings()

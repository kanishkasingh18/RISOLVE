import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "RISOLVE API"
    VERSION: str = "0.1.0"
    RISOLVE_ENV: str = os.getenv("RISOLVE_ENV", "development")  # development, staging, production
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    # Database Configuration
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        f"sqlite:///{os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'risolve.db'))}"
    )
    
    # Security & Auth Settings
    RISOLVE_AUTH_MODE: str = os.getenv("RISOLVE_AUTH_MODE", "demo")  # demo, public_demo, production
    RISOLVE_AUTH_SECRET: str = os.getenv("RISOLVE_AUTH_SECRET", "risolve-dev-secret-key-change-in-production-2026")
    RISOLVE_ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("RISOLVE_ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    RISOLVE_ALLOWED_ORIGINS: str = os.getenv("RISOLVE_ALLOWED_ORIGINS", "http://localhost:5173")
    RISOLVE_AUTO_SEED_DEMO: bool = os.getenv("RISOLVE_AUTO_SEED_DEMO", "true").lower() in ("1", "true", "yes")

    # AI Provider Settings
    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "mock")  # mock, gemini
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", os.getenv("GEMINI_API_KEY", os.getenv("AI_API_KEY", "")))
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gemini-2.5-flash")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    def validate_configuration(self):
        """Validate startup configuration and raise clear errors for invalid production states."""
        env_clean = self.RISOLVE_ENV.lower().strip()
        auth_clean = self.RISOLVE_AUTH_MODE.lower().strip()

        if env_clean == "production":
            if auth_clean == "demo":
                raise ValueError("CONFIG ERROR: RISOLVE_ENV='production' cannot run with RISOLVE_AUTH_MODE='demo'. Set RISOLVE_AUTH_MODE='production' or 'public_demo'.")
            if auth_clean not in ("production", "public_demo"):
                raise ValueError(f"CONFIG ERROR: Unsupported RISOLVE_AUTH_MODE='{self.RISOLVE_AUTH_MODE}' in production.")
            if self.RISOLVE_AUTH_SECRET == "risolve-dev-secret-key-change-in-production-2026" or len(self.RISOLVE_AUTH_SECRET) < 32:
                raise ValueError("CONFIG ERROR: Insecure or default RISOLVE_AUTH_SECRET in production environment. A high-entropy secret (>= 32 chars) is required.")
            if self.RISOLVE_ALLOWED_ORIGINS.strip() == "*":
                raise ValueError("CONFIG ERROR: RISOLVE_ALLOWED_ORIGINS='*' is not allowed in production when credentials are enabled.")

settings = Settings()
settings.validate_configuration()

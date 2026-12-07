from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "Ethiopia Job Hub API"
    environment: str = "development"
    secret_key: str = "CHANGE_ME_TO_A_LONG_RANDOM_SECRET_IN_PRODUCTION"
    access_token_expire_minutes: int = 60 * 24
    database_url: str = "sqlite:///./ethiopia_jobs.db"
    frontend_origin: str = "http://localhost:3000"
    admin_email: str = "admin@ethiopiajobs.local"
    admin_password: str = "ChangeMe123!"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from: str | None = None
    upload_dir: str = "./uploads"
    max_upload_mb: int = 5
    crawler_user_agent: str = "EthiopiaJobHubBot/1.0 (+contact admin)"
    crawler_interval_minutes: int = 30

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "agent-workflow-automation"
    debug: bool = False
    api_key: str = "change-me"

    # Database
    database_url: str = "postgresql+asyncpg://agent:agent@localhost:5432/agent"

    # Google AI
    google_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    # n8n
    n8n_base_url: str = "http://localhost:5678"
    n8n_api_key: str = ""

    # Email
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    email_from: str = ""

    # Telegram
    telegram_bot_token: str = ""
    telegram_default_chat_id: str = ""


settings = Settings()

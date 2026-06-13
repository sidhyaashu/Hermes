from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    APP_NAME: str = "Advanced DB Query Agent"
    ENV: str = "development"

    # OpenRouter API Key and Models
    OPENROUTER_API_KEY: str
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_MODEL: str = "google/gemini-2.5-flash"
    OPENROUTER_SMALL_MODEL: str = "google/gemini-2.5-flash:free"
    OPENROUTER_REASONING_MODEL: str = "google/gemini-2.5-flash"

    # Target Financial Database credentials
    TARGET_DB_HOST: str = "target_financial_db"
    TARGET_DB_PORT: int = 5432
    TARGET_DB_NAME: str = "financial_db"
    TARGET_DB_USER: str = "query_agent_readonly"
    TARGET_DB_PASSWORD: str = "agent_readonly_pass"

    # Agent Internal Memory Database credentials
    MEMORY_DB_HOST: str = "agent_memory_db"
    MEMORY_DB_PORT: int = 5432
    MEMORY_DB_NAME: str = "agent_memory"
    MEMORY_DB_USER: str = "agent_user"
    MEMORY_DB_PASSWORD: str = "agent_password"

    # Redis configuration
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379

    # Operations & Validation settings
    MAX_QUERY_ROWS: int = 500
    SQL_STATEMENT_TIMEOUT_MS: int = 10000
    ENABLE_QUERY_REPAIR: bool = True
    ENABLE_SCHEMA_AUTO_EXPLORE: bool = True

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()

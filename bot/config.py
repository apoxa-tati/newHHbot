import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


# Загружаем .env файл при импорте модуля, если не в тестовом режиме
if not os.getenv("TESTING"):
    load_dotenv()


class Settings(BaseSettings):
    # Токен Telegram бота
    tg_bot_api_key: str = Field(default="test_token", validation_alias="TG_BOT_API_KEY")
    # URL базы данных PostgreSQL
    database_url: str = Field(default="sqlite+aiosqlite:///./test.db", validation_alias="DATABASE_URL")
    # API ключ для LLM сервиса
    llm_api_key: str = Field(default="test_key", validation_alias="LLM_API_KEY")
    # Базовый URL для LLM API (для OpenRouter)
    llm_base_url: str = Field(default="https://openrouter.ai/api/v1", validation_alias="LLM_BASE_URL")
    # Модель LLM для использования
    llm_model: str = Field(default="gpt-3.5-turbo", validation_alias="LLM_MODEL")
    # Уровень логирования
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")
    # Окружение (dev/prod)
    env: str = Field(default="dev", validation_alias="ENV")

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore"
    )


# Создаем глобальный экземпляр настроек
settings = Settings()
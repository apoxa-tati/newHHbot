from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Токен Telegram бота
    tg_bot_api_key: str = "test_token"
    # URL базы данных PostgreSQL
    database_url: str = "sqlite+aiosqlite:///./test.db"
    # API ключ для LLM сервиса
    llm_api_key: str = "test_key"
    # Базовый URL для LLM API (для OpenRouter)
    llm_base_url: str = "https://openrouter.ai/api/v1"
    # Модель LLM для использования
    llm_model: str = "gpt-3.5-turbo"
    # Уровень логирования
    log_level: str = "INFO"
    # Окружение (dev/prod)
    env: str = "test"

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"


# Создаем глобальный экземпляр настроек
settings = Settings()
import pytest
from unittest.mock import patch
from bot.config import Settings


def test_settings_load_from_env():
    """
    Тестирование загрузки настроек из .env файла
    """
    # Проверяем, что настройки загружаются правильно
    settings = Settings()

    # Проверяем, что основные настройки существуют
    assert hasattr(settings, 'tg_bot_api_key')
    assert hasattr(settings, 'database_url')
    assert hasattr(settings, 'llm_api_key')
    assert hasattr(settings, 'llm_base_url')
    assert hasattr(settings, 'llm_model')
    assert hasattr(settings, 'log_level')
    assert hasattr(settings, 'env')

    # Проверяем, что они не пустые (поскольку загружаются из .env)
    assert settings.tg_bot_api_key is not None
    assert settings.database_url is not None
    assert settings.llm_api_key is not None
    assert settings.llm_base_url is not None
    assert settings.llm_model is not None


def test_settings_priority_with_env_vars():
    """
    Тестирование приоритета переменных окружения над .env
    """
    with patch.dict('os.environ', {
        'TG_BOT_API_KEY': 'test_token',
        'DATABASE_URL': 'postgresql://test:test@localhost/test',
        'LLM_API_KEY': 'test_openrouter_key',
        'LLM_BASE_URL': 'https://openrouter.ai/api/v1',
        'LLM_MODEL': 'gpt-3.5-turbo',
        'LOG_LEVEL': 'DEBUG',
        'ENV': 'test'
    }):
        # В тестах создаем новый экземпляр настроек с переменными окружения
        # (в реальности это будет так работать при запуске из консоли)
        import importlib
        import sys

        # Удаляем из кэша модуль, чтобы перезагрузить его с новыми переменными
        if 'bot.config' in sys.modules:
            del sys.modules['bot.config']

        from bot.config import Settings as NewSettings
        settings = NewSettings()

        assert settings.tg_bot_api_key == 'test_token'
        assert settings.database_url == 'postgresql://test:test@localhost/test'
        assert settings.llm_api_key == 'test_openrouter_key'
        assert settings.llm_base_url == 'https://openrouter.ai/api/v1'
        assert settings.llm_model == 'gpt-3.5-turbo'
        assert settings.log_level == 'DEBUG'
        assert settings.env == 'test'
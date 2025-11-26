import pytest
import sys
from pathlib import Path
from unittest.mock import patch
import os

# Добавляем корневую директорию проекта в путь Python
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Подменяем переменные окружения перед импортом основного модуля конфигурации
os.environ['TG_BOT_API_KEY'] = 'test_token'
os.environ['DATABASE_URL'] = 'sqlite+aiosqlite:///./test.db'
os.environ['LLM_API_KEY'] = 'test_key'
os.environ['LLM_BASE_URL'] = 'https://openrouter.ai/api/v1'
os.environ['LLM_MODEL'] = 'gpt-3.5-turbo'
os.environ['LOG_LEVEL'] = 'INFO'
os.environ['ENV'] = 'test'


@pytest.fixture(autouse=True)
def setup_test_environment():
    """Настройка тестового окружения"""
    # Подменяем переменные окружения для всех тестов
    original_env = {}
    test_vars = {
        'TG_BOT_API_KEY': 'test_token',
        'DATABASE_URL': 'sqlite+aiosqlite:///./test.db',
        'LLM_API_KEY': 'test_key',
        'LLM_BASE_URL': 'https://openrouter.ai/api/v1',
        'LLM_MODEL': 'gpt-3.5-turbo',
        'LOG_LEVEL': 'INFO',
        'ENV': 'test'
    }

    # Сохраняем оригинальные значения
    for key, value in test_vars.items():
        original_env[key] = os.environ.get(key)
        os.environ[key] = value

    yield

    # Восстанавливаем оригинальные значения
    for key, original_value in original_env.items():
        if original_value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = original_value


@pytest.fixture
def sample_vacancy_data():
    """Пример данных вакансии для тестов"""
    return {
        "id": "123456",
        "name": "Тестовая вакансия",
        "employer": {"name": "Тестовая компания"},
        "area": {"name": "Москва"},
        "salary": {"from": 100000, "to": 150000},
        "alternate_url": "https://hh.ru/vacancy/123456",
        "description": "Тестовое описание вакансии",
        "snippet": {
            "requirement": "Тестовые требования",
            "responsibility": "Тестовые обязанности"
        }
    }


@pytest.fixture
def sample_user_data():
    """Пример данных пользователя для тестов"""
    return {
        "tg_user_id": 123456789,
        "username": "test_user",
        "first_name": "Test",
        "last_name": "User",
        "language_code": "ru",
        "city": "Москва",
        "hh_area_id": 1
    }


@pytest.fixture
def mock_message():
    """Мок сообщения для тестов"""
    from unittest.mock import Mock, AsyncMock
    from aiogram.types import Message, User as TelegramUser

    mock_user = Mock(spec=TelegramUser)
    mock_user.id = 123456789
    mock_user.username = "test_user"
    mock_user.first_name = "Test"
    mock_user.last_name = "User"
    mock_user.language_code = "ru"

    mock_message = Mock(spec=Message)
    mock_message.from_user = mock_user
    mock_message.text = "test message"
    mock_message.answer = AsyncMock()

    return mock_message
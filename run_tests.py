"""
Файл для запуска тестов
"""
import pytest
import sys
import os

# Добавляем директорию проекта в путь
project_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_dir)

# Устанавливаем тестовые переменные окружения до импорта любых модулей
os.environ['TG_BOT_API_KEY'] = 'test_token'
os.environ['DATABASE_URL'] = 'sqlite+aiosqlite:///./test.db'
os.environ['LLM_API_KEY'] = 'test_key'
os.environ['LLM_BASE_URL'] = 'https://openrouter.ai/api/v1'
os.environ['LLM_MODEL'] = 'gpt-3.5-turbo'
os.environ['LOG_LEVEL'] = 'INFO'
os.environ['ENV'] = 'test'

if __name__ == "__main__":
    # Запускаем pytest для тестов
    exit_code = pytest.main([
        "tests/",
        "-v",
        "--tb=short"
    ])
    sys.exit(exit_code)
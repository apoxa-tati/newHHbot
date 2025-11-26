#!/usr/bin/env python3
"""
Скрипт для выполнения миграций базы данных
"""
import asyncio
import sys
from alembic.config import Config
from alembic import command
from bot.config import settings


def run_migrations():
    """
    Запуск миграций
    """
    # Создаем конфигурацию Alembic
    alembic_cfg = Config()
    alembic_cfg.set_main_option("script_location", "alembic")
    # Устанавливаем URL базы данных из настроек
    alembic_cfg.set_main_option("sqlalchemy.url",
                                settings.database_url.replace("postgresql+asyncpg://", "postgresql://", 1))

    print("Применяем миграции...")

    try:
        # Проверяем текущее состояние миграций
        print("Текущее состояние миграций:")
        command.current(alembic_cfg)

        # Применяем миграции
        print("Применяем все миграции...")
        command.upgrade(alembic_cfg, "head")

        print("Миграции успешно применены!")

    except Exception as e:
        print(f"Ошибка при применении миграций: {e}")
        return False

    return True


if __name__ == "__main__":
    success = run_migrations()
    if not success:
        sys.exit(1)
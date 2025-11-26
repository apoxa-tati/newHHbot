#!/usr/bin/env python3
"""
Скрипт для генерации новой миграции
"""
import sys
from alembic.config import Config
from alembic import command
from bot.config import settings


def generate_migration():
    """
    Генерация новой миграции
    """
    # Создаем конфигурацию Alembic
    alembic_cfg = Config()
    alembic_cfg.set_main_option("script_location", "alembic")
    # Устанавливаем URL базы данных из настроек
    alembic_cfg.set_main_option("sqlalchemy.url",
                                settings.database_url.replace("postgresql+asyncpg://", "postgresql://", 1))

    print("Генерируем новую миграцию...")

    try:
        # Проверяем текущее состояние миграций
        print("Текущее состояние миграций:")
        command.current(alembic_cfg)

        # Генерируем новую миграцию
        print("Генерируем новую миграцию...")
        command.revision(alembic_cfg, autogenerate=True, message="Update database schema to match models")

        print("Миграция сгенерирована!")

    except Exception as e:
        print(f"Ошибка при генерации миграции: {e}")
        return False

    return True


if __name__ == "__main__":
    success = generate_migration()
    if not success:
        sys.exit(1)
import asyncio
import logging
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import AsyncAdaptedQueuePool
from bot.config import settings
from sqlalchemy import text


logger = logging.getLogger(__name__)

# Глобальные переменные
engine = None
async_session = None


from typing import Tuple

def convert_postgres_url(url: str) -> Tuple[str, dict]:
    """
    Преобразование стандартного URL PostgreSQL в формат asyncpg
    """
    # Заменяем postgres:// на postgresql+asyncpg://
    if url.startswith("postgres://"):
        async_url = url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif url.startswith("postgresql://"):
        async_url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    else:
        # Если URL уже в async формате или другой схемы, возвращаем как есть с пустыми connect_args
        return url, {}

    # Извлечение параметров запроса для настроек SSL
    parts = async_url.split("?", 1)
    base_url = parts[0]
    query_params = parts[1] if len(parts) > 1 else ""

    connect_args = {}
    if query_params:
        for param in query_params.split("&"):
            key, value = param.split("=", 1) if "=" in param else (param, "")
            if key == "sslmode":
                connect_args["ssl"] = value.lower() != "disable"

    return base_url, connect_args


async def init_database():
    """
    Инициализация движка базы данных и проверка соединения
    """
    global engine, async_session

    try:
        # Преобразование URL для asyncpg
        async_url, connect_args = convert_postgres_url(settings.database_url)

        # Создание асинхронного движка
        engine = create_async_engine(
            async_url,
            pool_size=3,
            max_overflow=0,
            pool_pre_ping=True,
            pool_recycle=180,
            poolclass=AsyncAdaptedQueuePool,
            connect_args=connect_args
        )

        # Создание фабрики асинхронных сессий
        async_session = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False
        )

        # Создание таблиц из моделей
        from bot.db.models import Base
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        # Проверка соединения с повторными попытками
        max_retries = 3
        for attempt in range(max_retries):
            try:
                async with engine.begin() as conn:
                    await conn.execute(text("SELECT 1"))
                logger.info("Соединение с базой данных установлено успешно")
                return True
            except Exception as e:
                logger.warning(f"Попытка подключения к базе данных {attempt + 1} не удалась: {e}")
                if attempt == max_retries - 1:
                    raise
                await asyncio.sleep(2 ** attempt)  # Экспоненциальная задержка

    except Exception as e:
        logger.error(f"Не удалось инициализировать базу данных: {e}")
        raise


async def close_database():
    """
    Закрытие движка базы данных
    """
    global engine
    if engine:
        await engine.dispose()
        logger.info("Соединение с базой данных закрыто")


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Асинхронный менеджер контекста для сессий базы данных
    """
    if async_session is None:
        raise RuntimeError("База данных не инициализирована. Вызовите init_database() сначала.")

    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()
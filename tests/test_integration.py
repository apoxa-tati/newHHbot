import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from bot.db.database import init_database, close_database
from bot.services import hh_service, openai_service
from bot.utils.scheduler import setup_scheduler, cleanup_scheduler


@pytest.mark.asyncio
async def test_database_initialization():
    """
    Тестирование инициализации базы данных
    """
    # Мокаем движок базы данных
    with patch('bot.db.database.create_async_engine') as mock_create_engine, \
         patch('bot.db.database.AsyncAdaptedQueuePool') as mock_pool_class, \
         patch('bot.db.database.async_sessionmaker') as mock_sessionmaker:

        mock_engine = MagicMock()
        mock_connection = AsyncMock()

        # Настройка моков
        mock_create_engine.return_value = mock_engine
        mock_sessionmaker.return_value = MagicMock()

        # Мокаем метод begin у движка
        mock_engine.begin = AsyncMock()
        mock_context_manager = AsyncMock()
        mock_context_manager.__aenter__ = AsyncMock(return_value=mock_connection)
        mock_context_manager.__aexit__ = AsyncMock(return_value=None)
        mock_engine.begin.return_value = mock_context_manager
        mock_connection.execute = AsyncMock()

        # Вызываем инициализацию
        result = await init_database()

        # Проверяем результат
        assert result is True
        mock_create_engine.assert_called()


@pytest.mark.asyncio
async def test_hh_service_initialization():
    """
    Тестирование инициализации HH сервиса
    """
    with patch('bot.services.hh_service.httpx.AsyncClient') as mock_client_class:
        mock_client = AsyncMock()
        mock_client.models.list = AsyncMock()  # Добавляем атрибут models.list
        mock_client_class.return_value = mock_client

        # Вызываем инициализацию
        result = await hh_service.init_session()

        # Проверяем результат
        assert result is True
        mock_client_class.assert_called()


@pytest.mark.asyncio
async def test_openai_service_initialization():
    """
    Тестирование инициализации OpenRouter сервиса
    """
    with patch('bot.services.openai_service.openai.AsyncOpenAI') as mock_client_class:
        mock_client = MagicMock()
        mock_client.models = MagicMock()
        mock_client.models.list = AsyncMock()
        mock_client_class.return_value = mock_client

        # Вызываем инициализацию
        result = await openai_service.init_service()

        # Проверяем результат
        assert result is True
        mock_client_class.assert_called()


def test_scheduler_setup():
    """
    Тестирование настройки планировщика
    """
    # Запускаем в отдельном потоке asyncio event loop для теста планировщика
    async def run_scheduler_test():
        try:
            setup_scheduler()
            cleanup_scheduler()
            return True
        except Exception as e:
            print(f"Scheduler test error: {e}")
            return False

    # Создаем новый event loop для запуска асинхронной функции
    import threading
    result = [None]
    def run_in_thread():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result[0] = loop.run_until_complete(run_scheduler_test())
        finally:
            loop.close()

    thread = threading.Thread(target=run_in_thread)
    thread.start()
    thread.join()

    assert result[0] is True


# Интеграционный тест для проверки всех компонентов вместе
@pytest.mark.asyncio
async def test_full_initialization_sequence():
    """
    Тестирование полной последовательности инициализации
    """
    # Мокаем все компоненты
    with patch('bot.db.database.create_async_engine'), \
         patch('bot.db.database.AsyncAdaptedQueuePool'), \
         patch('bot.db.database.async_sessionmaker'), \
         patch('bot.db.database.engine'), \
         patch('bot.services.hh_service.httpx.AsyncClient'), \
         patch('bot.services.openai_service.openai.AsyncOpenAI'), \
         patch('bot.utils.scheduler.bot_scheduler'):

        # Инициализация базы данных
        db_result = await init_database()
        assert db_result is True

        # Инициализация HH сервиса
        hh_result = await hh_service.init_session()
        assert hh_result is True

        # Инициализация OpenRouter сервиса
        openai_result = await openai_service.init_service()
        assert openai_result is True

        # Настройка планировщика
        try:
            setup_scheduler()
            cleanup_scheduler()
        except Exception as e:
            # Если планировщик не может быть запущен в тесте, просто пропускаем
            pass

        # Очистка
        try:
            await close_database()
        except:
            pass  # Игнорируем ошибки при очистке в тесте
        try:
            await hh_service.close_session()
        except:
            pass  # Игнорируем ошибки при очистке в тесте
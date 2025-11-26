import asyncio
import os
import logging
from aiogram import Bot, Dispatcher
from bot.config import settings
from bot.db.database import init_database, close_database
from bot.services import hh_service, openai_service
from bot.utils.scheduler import setup_scheduler, cleanup_scheduler
from bot.handlers import register_all_handlers
from bot.handlers.daily_subscription import schedule_daily_subscription
from bot.utils.logging import setup_logging, get_logger


# Инициализация логгера
setup_logging()
logger = get_logger(__name__)


async def on_startup(bot: Bot):
    """
    Обработчик запуска бота
    """
    try:
        logger.info("Запуск HH Bot...")

        # Создание директории для логов
        os.makedirs("logs", exist_ok=True)
        logger.info("Директория логов создана/проверена")

        # Инициализация базы данных
        await init_database()
        logger.info("База данных инициализирована")

        # Инициализация сервиса HH
        await hh_service.init_session()
        logger.info("Сервис HH инициализирован")

        # Инициализация сервиса OpenRouter
        await openai_service.init_service()
        logger.info("Сервис OpenRouter инициализирован")

        # Настройка планировщика
        setup_scheduler()
        logger.info("Планировщик настроен")

        # Планирование ежедневной рассылки вакансий
        schedule_daily_subscription(bot)
        logger.info("Ежедневная рассылка вакансий запланирована")

        logger.info("HH Bot успешно запущен")

    except Exception as e:
        logger.error(f"Ошибка при запуске: {e}")
        raise


async def on_shutdown(bot: Bot):
    """
    Обработчик остановки бота
    """
    try:
        logger.info("Остановка HH Bot...")

        # Очистка планировщика
        cleanup_scheduler()
        logger.info("Планировщик очищен")

        # Закрытие сессии HH сервиса
        await hh_service.close_session()
        logger.info("Сессия HH сервиса закрыта")

        # Закрытие базы данных
        await close_database()
        logger.info("Соединение с базой данных закрыто")

        logger.info("HH Bot успешно остановлен")

    except Exception as e:
        logger.error(f"Ошибка при остановке: {e}")
        raise


async def main():
    """
    Основная функция для запуска бота
    """
    # Создание экземпляра бота
    bot = Bot(token=settings.tg_bot_api_key)

    # Создание диспетчера
    dp = Dispatcher()

    # Регистрация обработчиков запуска и остановки
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # Регистрация всех обработчиков
    register_all_handlers(dp)

    # Запуск опроса
    try:
        logger.info("Запуск опроса бота...")
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Ошибка при опросе: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
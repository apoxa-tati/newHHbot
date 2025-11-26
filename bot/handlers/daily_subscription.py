import asyncio
import logging
from datetime import datetime, timedelta
from aiogram import Bot
from bot.db.database import get_db_session
from bot.db.user_repository import UserRepository
from bot.services import hh_service
from bot.utils.logging import log_info


logger = logging.getLogger(__name__)


async def daily_vacancy_subscription(bot: Bot):
    """
    Ежедневная рассылка вакансий пользователям
    """
    try:
        logger.info("Начало ежедневной рассылки вакансий")
        
        # Получаем пользователей, подписаных на рассылку
        async for session in get_db_session():
            user_repo = UserRepository(session)
            users = await user_repo.get_users_for_daily_subscription()
        
        for user in users:
            try:
                # Получаем настройки поиска пользователя
                search_settings = user.search_settings or {}
                
                # Подготавливаем параметры поиска
                query = search_settings.get('position') or user.desired_position or 'разработчик'
                area_id = user.hh_area_id
                salary = search_settings.get('min_salary')
                experience = search_settings.get('experience')
                
                # Определяем дату, после которой ищем вакансии (например, за последние 3 дня)
                date_from = (datetime.now() - timedelta(days=3)).strftime('%Y-%m-%d')
                
                # Ищем новые вакансии
                search_params = {
                    'text': query,
                    'area': area_id,
                    'salary': salary,
                    'experience': experience,
                    'date_from': date_from
                }
                
                # Добавляем дополнительные фильтры из настроек
                if 'employment_types' in search_settings:
                    # Применяем фильтры по типу занятости
                    pass  # В реальном приложении нужно добавить обработку этих фильтров
                
                search_results = await hh_service.search_vacancies(**search_params)
                
                if search_results and search_results.get("items"):
                    # Берем первые 5-10 вакансий
                    vacancies = search_results["items"][:10]
                    
                    # Отправляем вакансии пользователю
                    message = f"📌 <b>Новые вакансии за последние дни для вас:</b>\n\n"
                    
                    for i, vacancy in enumerate(vacancies[:5], 1):  # Отправляем первые 5 вакансий
                        vacancy_text = format_vacancy_for_subscription(vacancy)
                        message += f"{i}. {vacancy_text}\n\n"
                    
                    # Добавляем кнопки для просмотра всех вакансий
                    from aiogram.utils.keyboard import InlineKeyboardBuilder
                    keyboard = InlineKeyboardBuilder()
                    keyboard.button(text="🔍 Посмотреть все вакансии", callback_data="show_all_vacancies")
                    
                    try:
                        await bot.send_message(
                            chat_id=user.tg_user_id,
                            text=message,
                            reply_markup=keyboard.as_markup()
                        )
                        log_info(f"Вакансии отправлены пользователю {user.tg_user_id}", user_id=user.tg_user_id)
                    except Exception as e:
                        logger.error(f"Не удалось отправить вакансии пользователю {user.tg_user_id}: {e}")
                else:
                    # Если вакансий нет, отправляем сообщение об этом
                    try:
                        await bot.send_message(
                            chat_id=user.tg_user_id,
                            text="К сожалению, на сегодня не нашлось новых вакансий, подходящих под ваши критерии."
                        )
                    except Exception as e:
                        logger.error(f"Не удалось отправить сообщение пользователю {user.tg_user_id}: {e}")
                        
            except Exception as e:
                logger.error(f"Ошибка при обработке пользователя {user.tg_user_id} в рассылке: {e}")
                continue
        
        logger.info("Ежедневная рассылка вакансий завершена")
    except Exception as e:
        logger.error(f"Ошибка в ежедневной рассылке вакансий: {e}")


def format_vacancy_for_subscription(vacancy):
    """
    Форматирование вакансии для рассылки
    """
    title = vacancy.get('name', 'Не указано')
    company = vacancy.get('employer', {}).get('name', 'Не указано') if vacancy.get('employer') else 'Не указано'
    city = vacancy.get('area', {}).get('name', 'Не указано') if vacancy.get('area') else 'Не указано'
    
    # Форматирование зарплаты
    salary_info = []
    salary = vacancy.get('salary')
    if salary:
        if salary.get('from'):
            salary_info.append(f"{salary['from']} руб.")
        if salary.get('to'):
            salary_info.append(f"до {salary['to']} руб.")
        if salary_info:
            salary_str = " - ".join(salary_info)
        else:
            salary_str = "Не указано"
    else:
        salary_str = "Не указано"
    
    url = vacancy.get('alternate_url', '')
    
    return f"<b>{title}</b>\nКомпания: {company}\nГород: {city}\nЗарплата: {salary_str}\nСсылка: {url}"


def schedule_daily_subscription(bot: Bot):
    """
    Функция для планирования ежедневной рассылки
    """
    from bot.utils.scheduler import bot_scheduler
    # Планируем выполнение каждый день в 9:00 утра
    bot_scheduler.add_job(
        func=lambda: asyncio.create_task(daily_vacancy_subscription(bot)),
        trigger="cron",
        hour=9,
        minute=0,
        id='daily_vacancy_subscription'
    )
    logger.info("Ежедневная рассылка вакансий запланирована на 9:00 утра")
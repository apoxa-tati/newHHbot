from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from bot.db.database import get_db_session
from bot.db.user_repository import UserRepository
from bot.db.vacancy_repository import VacancyRepository
from bot.services import hh_service
from bot.utils.logging import log_info


router = Router()


@router.message(Command("vacancies"))
async def vacancies_command(message: Message):
    """
    Handle /vacancies command - show recent vacancies for the user
    """
    if not message.from_user:
        return

    tg_user_id = message.from_user.id

    # Check if user is registered
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)

    if not user:
        await message.answer("Вы еще не зарегистрированы. Используйте команду /start для начала.")
        return

    # Get recent vacancies for the user
    # For now, getting top vacancies from HH without filters
    # In the future, we'll use user's search_settings to filter
    try:
        # Use user's search settings or default values
        search_settings = user.search_settings or {}
        query = search_settings.get('position', 'разработчик')  # Default query
        area_id = user.hh_area_id or 1  # Default to Moscow if not set

        search_results = await hh_service.search_vacancies(
            text=query,
            area=area_id,
            salary=search_settings.get('min_salary'),
            experience=search_settings.get('experience')
        )

        if not search_results.get("items"):
            await message.answer("К сожалению, не найдено вакансий по вашим критериям.")
            return

        # Prepare vacancies for display
        vacancies = search_results["items"][:10]  # Get first 10 vacancies

        # Format and send vacancies
        for vacancy in vacancies[:5]:  # Send first 5 vacancies
            vacancy_text = format_vacancy(vacancy)

            # Create inline keyboard with buttons for each vacancy
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            keyboard = InlineKeyboardBuilder()

            vacancy_id = vacancy.get('id')
            keyboard.button(text="📄 Сгенерировать cover letter", callback_data=f"cover_{vacancy_id}")
            keyboard.button(text="👎 Неинтересно", callback_data=f"skip_{vacancy_id}")

            keyboard.adjust(1)

            await message.answer(vacancy_text, reply_markup=keyboard.as_markup())

    except Exception as e:
        await message.answer("Произошла ошибка при получении вакансий. Пожалуйста, попробуйте позже.")
        log_info(f"Error getting vacancies for user {tg_user_id}: {e}", user_id=tg_user_id)


def format_vacancy(vacancy):
    """
    Format a vacancy for display
    """
    title = vacancy.get('name', 'Не указано')
    company = vacancy.get('employer', {}).get('name', 'Не указано') if vacancy.get('employer') else 'Не указано'
    city = vacancy.get('area', {}).get('name', 'Не указано') if vacancy.get('area') else 'Не указано'

    # Format salary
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

    vacancy_text = (
        f"ID: {vacancy.get('id')}\n"
        f"<b>{title}</b>\n"
        f"Компания: {company}\n"
        f"Город: {city}\n"
        f"Зарплата: {salary_str}\n"
        f"Ссылка: {url}"
    )

    return vacancy_text


@router.callback_query(F.data.startswith("cover_"))
async def generate_cover_letter(callback: CallbackQuery):
    """
    Handle cover letter generation request
    """
    vacancy_id = callback.data.replace("cover_", "")

    # Get user profile for cover letter generation
    tg_user_id = callback.from_user.id
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)

    if not user:
        await callback.answer("Пользователь не найден", show_alert=True)
        return

    # Check if user has LLM settings
    if not user.llm_settings or not all(key in user.llm_settings for key in ['base_url', 'api_key', 'model']):
        await callback.answer(
            "Для генерации сопроводительного письма необходимо настроить LLM. "
            "Используйте команду /search_settings и выберите 'Настройки LLM'.",
            show_alert=True
        )
        return

    # Here we would call the OpenAI service to generate a cover letter
    # For now, just send a placeholder message
    try:
        from bot.services.openai_service import generate_cover_letter_for_vacancy
        cover_letter = await generate_cover_letter_for_vacancy(user, vacancy_id)

        await callback.message.answer(f"Ваше сопроводительное письмо:\n\n{cover_letter}")
        await callback.answer("Сопроводительное письмо сгенерировано!")
    except Exception as e:
        await callback.answer(f"Ошибка при генерации письма: {e}", show_alert=True)


@router.callback_query(F.data.startswith("skip_"))
async def skip_vacancy(callback: CallbackQuery):
    """
    Handle skip vacancy request
    """
    vacancy_id = callback.data.replace("skip_", "")

    await callback.answer("Вакансия отмечена как 'неинтересная'", show_alert=False)

    # In a real implementation, we might store this in the database to avoid showing again
    # For now, just acknowledge the action
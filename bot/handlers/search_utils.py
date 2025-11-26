from typing import List, Dict, Any, Optional
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy.ext.asyncio import AsyncSession
from bot.db.search_query_repository import SearchQueryRepository
from bot.db.vacancy_repository import VacancyRepository
from bot.db.user_search_result_repository import UserSearchResultRepository
from bot.services import hh_service
from bot.utils.logging import log_info


async def execute_search(query: str, area_id: Optional[int] = None, user_preferences: Optional[Dict] = None) -> Dict[str, Any]:
    """
    Execute search on HH.ru API with user preferences
    """
    # Prepare search parameters based on user preferences
    salary = None
    experience = None
    employment = None
    schedule = None
    per_page = 50  # Get more results to have a good cache

    if user_preferences:
        # Set minimum salary
        salary = user_preferences.get('min_salary')

        # Set experience based on years
        experience_years = user_preferences.get('experience_years')
        if experience_years is not None:
            if experience_years == 0:
                experience = 'noExperience'
            elif 1 <= experience_years <= 3:
                experience = 'between1And3'
            elif 3 <= experience_years <= 6:
                experience = 'between3And6'
            elif experience_years > 6:
                experience = 'moreThan6'

        # Set employment type
        employment_type = user_preferences.get('employment_type')
        if employment_type == 1:  # Полная занятость
            employment = 'full'
        elif employment_type == 2:  # Частичная занятость
            employment = 'part'
        elif employment_type == 3:  # Удаленная работа
            schedule = 'remote'

        # Set schedule based on remote work preference
        remote_work = user_preferences.get('remote_work')
        if remote_work == 1:  # Только удаленная работа
            schedule = 'remote'
        elif remote_work == 2:  # Гибридный формат
            schedule = 'flexible'

    search_results = await hh_service.search_vacancies(
        query=query,
        area_id=area_id,
        salary=salary,
        experience=experience,
        employment=employment,
        schedule=schedule,
        per_page=per_page
    )
    return search_results


async def cache_vacancies(session: AsyncSession, vacancies_data: List[Dict[str, Any]]) -> List:
    """
    Cache vacancies in database
    """
    vacancy_repo = VacancyRepository(session)
    cached_vacancies = await vacancy_repo.bulk_upsert_vacancies(vacancies_data)
    log_info(f"Cached {len(cached_vacancies)} vacancies")
    return cached_vacancies


async def store_search_results(
    session: AsyncSession,
    user_id: int,
    search_query_id: int,
    vacancy_ids: List[int]
) -> List:
    """
    Store user search results in database
    """
    results_repo = UserSearchResultRepository(session)
    user_results = await results_repo.bulk_create_user_results(
        user_id=user_id,
        search_query_id=search_query_id,
        vacancy_ids=vacancy_ids
    )
    log_info(f"Stored {len(user_results)} search results for user {user_id}")
    return user_results


async def create_pagination_keyboard(
    current_page: int,
    total_results: int,
    search_query_id: int
) -> InlineKeyboardMarkup:
    """
    Create pagination keyboard for search results
    """
    page_size = 5
    total_pages = (total_results + page_size - 1) // page_size

    keyboard = []

    # Previous button
    if current_page > 1:
        keyboard.append([
            InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data=f"pagination_prev_{search_query_id}_{current_page}"
            )
        ])

    # Page info and next button
    row = []
    if current_page < total_pages:
        row.append(
            InlineKeyboardButton(
                text="Вперед ➡️",
                callback_data=f"pagination_next_{search_query_id}_{current_page}"
            )
        )

    if row:
        keyboard.append(row)

    # Generate cover letter button
    keyboard.append([
        InlineKeyboardButton(
            text="✉️ Сгенерировать сопроводительное письмо",
            callback_data=f"generate_cover_letter_{search_query_id}"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)


async def format_search_page(
    page_results: List[Dict],
    page_number: int
) -> str:
    """
    Format a page of search results for display
    """
    if not page_results:
        return "Нет результатов для отображения."

    formatted_results = [f"🔍 Результаты поиска (страница {page_number}):"]

    for i, result in enumerate(page_results, 1):
        usr = result['user_search_result']
        vacancy = result['vacancy']

        salary_info = ""
        if vacancy.salary_from or vacancy.salary_to:
            salary_from = f"{vacancy.salary_from}" if vacancy.salary_from else "не указано"
            salary_to = f"{vacancy.salary_to}" if vacancy.salary_to else "не указано"
            salary_info = f"\n💰 Зарплата: {salary_from} - {salary_to}"

        result_text = (
            f"{usr.position}. <b>{vacancy.title}</b>\n"
            f"🏢 {vacancy.company or 'Не указана'}\n"
            f"📍 {vacancy.city or 'Не указан'}{salary_info}\n"
            f"🔗 {vacancy.url}\n"
        )
        formatted_results.append(result_text)

    return "\n".join(formatted_results)


async def format_vacancy_with_buttons(
    vacancy: Dict,
    user_search_result: Dict,
    search_query_id: int
) -> tuple[str, InlineKeyboardMarkup]:
    """
    Format a single vacancy with buttons underneath
    """
    salary_info = ""
    if vacancy.salary_from or vacancy.salary_to:
        salary_from = f"{vacancy.salary_from}" if vacancy.salary_from else "не указано"
        salary_to = f"{vacancy.salary_to}" if vacancy.salary_to else "не указано"
        salary_info = f"\n💰 Зарплата: {salary_from} - {salary_to}"

    vacancy_text = (
        f"<b>{vacancy.title}</b>\n"
        f"🏢 {vacancy.company or 'Не указана'}\n"
        f"📍 {vacancy.city or 'Не указан'}{salary_info}\n"
        f"🔗 {vacancy.url}\n"
    )

    # Create buttons for this specific vacancy
    keyboard = [
        [
            InlineKeyboardButton(
                text="📄 Сгенерировать резюме",
                callback_data=f"generate_resume_{vacancy.hh_vacancy_id}"
            ),
            InlineKeyboardButton(
                text="✉️ Сгенерировать cover letter",
                callback_data=f"generate_cover_letter_vacancy_{vacancy.hh_vacancy_id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="👎 Неинтересно",
                callback_data=f"not_interesting_{user_search_result.id}"
            )
        ]
    ]

    return vacancy_text, InlineKeyboardMarkup(inline_keyboard=keyboard)


async def create_pagination_keyboard_for_handler(
    current_page: int,
    total_results: int,
    search_query_id: int
) -> InlineKeyboardMarkup:
    """
    Create pagination keyboard for search results (to be sent as a separate message)
    """
    page_size = 5
    total_pages = (total_results + page_size - 1) // page_size

    keyboard = []

    # Previous button
    if current_page > 1:
        keyboard.append([
            InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data=f"pagination_prev_{search_query_id}_{current_page}"
            )
        ])

    # Page info and next button
    row = []
    if current_page < total_pages:
        row.append(
            InlineKeyboardButton(
                text="Вперед ➡️",
                callback_data=f"pagination_next_{search_query_id}_{current_page}"
            )
        )

    if row:
        keyboard.append(row)

    # Generate cover letter for all results button
    keyboard.append([
        InlineKeyboardButton(
            text="✉️ Сгенерировать cover letter для всех",
            callback_data=f"generate_cover_letter_{search_query_id}"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)


async def get_vacancies_from_db(
    session: AsyncSession,
    user_id: int,
    search_query_id: int,
    offset: int = 0,
    limit: int = 5
) -> List[Dict]:
    """
    Get vacancies with details for a user's search query
    """
    results_repo = UserSearchResultRepository(session)
    return await results_repo.get_vacancies_for_user_query(user_id, search_query_id, offset, limit)
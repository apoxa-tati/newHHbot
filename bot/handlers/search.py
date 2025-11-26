from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from typing import Optional
import json
from bot.db.database import get_db_session
from bot.db.user_repository import UserRepository
from bot.db.search_query_repository import SearchQueryRepository
from bot.db.vacancy_repository import VacancyRepository
from bot.db.user_search_result_repository import UserSearchResultRepository
from bot.services import hh_service, openai_service
from bot.utils.logging import log_info
from .search_utils import (
    execute_search,
    cache_vacancies,
    store_search_results,
    create_pagination_keyboard,
    format_search_page,
    get_vacancies_from_db
)


router = Router()


class SearchStates(StatesGroup):
    waiting_for_query = State()


@router.message(Command("search"))
async def search_command(message: Message, state: FSMContext):
    """
    Handle /search command - ask for search query
    """
    if not message.from_user:
        return

    tg_user_id = message.from_user.id

    # Get user from database to check profile completion
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)

        if not user:
            await message.answer("Пожалуйста, сначала зарегистрируйтесь, используя команду /start")
            return

        # Check if profile is complete, if not redirect to profile creation
        if not user.profile_complete:
            await message.answer(
                "Для поиска вакансий сначала нужно заполнить профиль!\n\n"
                "Пожалуйста, используйте команду /create_profile, чтобы указать вашу должность, опыт, "
                "навыки и другие данные, которые помогут подобрать наиболее подходящие вакансии."
            )
            return

    await state.set_state(SearchStates.waiting_for_query)
    await message.answer("Введите поисковый запрос для поиска вакансий:")

    log_info(f"User {tg_user_id} initiated search", user_id=tg_user_id)


@router.message(SearchStates.waiting_for_query)
async def process_search_query(message: Message, state: FSMContext):
    """
    Process the search query provided by the user
    """
    if not message.from_user:
        return

    tg_user_id = message.from_user.id
    query_text = message.text

    # Get user from database to check location
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)

        if not user:
            await message.answer("Пожалуйста, сначала зарегистрируйтесь, используя команду /start")
            await state.clear()
            return

        # Create search query record
        search_query_repo = SearchQueryRepository(session)

        # Prepare search parameters
        search_params = {
            "area_id": user.hh_area_id,
            "text": query_text
        }

        search_query = await search_query_repo.create_search_query(
            user_id=user.id,
            query_text=query_text,
            search_params=search_params
        )

        # Perform search
        try:
            search_results = await execute_search(query_text, user.hh_area_id)

            if not search_results.get("vacancies"):
                await message.answer("К сожалению, не найдено вакансий по вашему запросу.")
                await state.clear()
                return

            # Cache vacancies
            cached_vacancies = await cache_vacancies(session, search_results["vacancies"])

            # Store search results
            vacancy_ids = [vac.id for vac in cached_vacancies]
            await store_search_results(session, user.id, search_query.id, vacancy_ids)

            # Update search query with results count
            search_query.results_count = len(vacancy_ids)
            await session.commit()

            # Get first page of results
            page_results = await get_vacancies_from_db(
                session, user.id, search_query.id, offset=0, limit=5
            )

            # Format and send the results
            formatted_page = await format_search_page(page_results, 1)
            keyboard = await create_pagination_keyboard(
                current_page=1,
                total_results=search_query.results_count,
                search_query_id=search_query.id
            )

            await message.answer(formatted_page, reply_markup=keyboard)
            await state.clear()

            log_info(f"Search completed for user {tg_user_id}", user_id=tg_user_id, query=query_text)

        except Exception as e:
            await message.answer("Произошла ошибка при поиске вакансий. Пожалуйста, попробуйте позже.")
            log_info(f"Search error for user {tg_user_id}: {e}", user_id=tg_user_id, query=query_text)
            await state.clear()


@router.callback_query(F.data.startswith("pagination_"))
async def handle_pagination(callback: CallbackQuery):
    """
    Handle pagination buttons
    """
    if not callback.from_user:
        return

    # Parse callback data
    data_parts = callback.data.split("_")
    if len(data_parts) < 3:
        await callback.answer("Некорректная команда")
        return

    action = data_parts[1]  # prev or next
    search_query_id = int(data_parts[2])
    current_page = int(data_parts[3])

    tg_user_id = callback.from_user.id

    # Get user's search results for the specific query
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)

        if not user:
            await callback.answer("Пользователь не найден")
            return

        page_size = 5
        offset = (current_page - 1) * page_size

        if action == "next":
            new_page = current_page + 1
            new_offset = offset + page_size
        elif action == "prev":
            new_page = max(1, current_page - 1)
            new_offset = max(0, offset - page_size)
        else:
            await callback.answer("Некорректная команда")
            return

        # Get paginated results
        page_results = await get_vacancies_from_db(
            session, user.id, search_query_id, offset=new_offset, limit=page_size
        )

        # Get total results count
        results_repo = UserSearchResultRepository(session)
        total_count = await results_repo.get_total_results_count(user.id, search_query_id)

        if not page_results and new_offset >= total_count:
            await callback.answer("Больше нет результатов", show_alert=True)
            return

        # Format and update message
        formatted_page = await format_search_page(page_results, new_page)
        keyboard = await create_pagination_keyboard(
            current_page=new_page,
            total_results=total_count,
            search_query_id=search_query_id
        )

        try:
            await callback.message.edit_text(formatted_page, reply_markup=keyboard)
            await callback.answer()
        except Exception:
            # In case the message is too old
            await callback.answer("Ошибка при обновлении страницы")


@router.callback_query(F.data.startswith("generate_cover_letter_"))
async def handle_generate_cover_letter(callback: CallbackQuery):
    """
    Handle generate cover letter button
    """
    if not callback.from_user:
        return

    tg_user_id = callback.from_user.id
    search_query_id = int(callback.data.replace("generate_cover_letter_", ""))

    # Get user profile for cover letter generation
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

    try:
        # Fetch the first few vacancies from this search query to use for cover letter generation
        async for session in get_db_session():
            results_repo = UserSearchResultRepository(session)
            search_results = await results_repo.get_vacancies_for_user_query(user.id, search_query_id, offset=0, limit=3)

            if not search_results:
                await callback.answer("Не найдено вакансий для генерации сопроводительного письма", show_alert=True)
                return

            # Take the first vacancy as the basis for the cover letter
            vacancy = search_results[0]['vacancy']

            # Prepare user info
            user_info = {
                'name': f"{user.first_name or ''} {user.last_name or ''}".strip(),
                'skills': ", ".join(user.skills) if user.skills else 'Не указаны',
                'experience': f"{user.experience_years} лет" if user.experience_years else 'Не указан',
                'level': user.level or 'Не указан',
                'education': user.education or 'Не указано',
                'desired_position': user.desired_position or 'Не указана',
                'city': user.city or 'Не указан'
            }

            # Generate cover letter using the existing function
            cover_letter = await openai_service.generate_cover_letter(vacancy.__dict__ if hasattr(vacancy, '__dict__') else {
                'title': vacancy.title,
                'company': vacancy.company,
                'city': vacancy.city,
                'description': getattr(vacancy, 'raw_data', {}).get('description', '') if hasattr(vacancy, 'raw_data') else '',
                'requirements': getattr(vacancy, 'raw_data', {}).get('snippet', {}).get('requirement', '') if hasattr(vacancy, 'raw_data') else ''
            }, user_info)

        if cover_letter:
            await callback.message.answer(f"Ваше сопроводительное письмо:\n\n{cover_letter}")
            await callback.answer("Сопроводительное письмо сгенерировано!")
        else:
            await callback.answer("Не удалось сгенерировать сопроводительное письмо", show_alert=True)

    except Exception as e:
        await callback.answer(f"Ошибка при генерации сопроводительного письма: {e}", show_alert=True)
from aiogram import Router, F
from aiogram.types import Message
from bot.db.database import get_db_session
from bot.db.user_repository import UserRepository
from bot.db.search_query_repository import SearchQueryRepository
from bot.db.vacancy_repository import VacancyRepository
from bot.db.user_search_result_repository import UserSearchResultRepository
from bot.handlers.search_utils import (
    execute_search,
    cache_vacancies,
    store_search_results,
    create_pagination_keyboard,
    format_search_page,
    get_vacancies_from_db
)
from bot.utils.logging import log_info


router = Router()


@router.message(F.text & ~F.command)
async def echo_message(message: Message):
    """
    Handle text messages as search queries if they're not commands
    """
    if not message.from_user:
        return
    
    tg_user_id = message.from_user.id
    query_text = message.text
    
    # Check if user exists
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)
        
        if not user:
            await message.answer("Пожалуйста, сначала зарегистрируйтесь, используя команду /start")
            return
        
        # Use the user's last search query as context, or create a new one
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
            
            log_info(f"Text search completed for user {tg_user_id}", user_id=tg_user_id, query=query_text)
            
        except Exception as e:
            await message.answer("Произошла ошибка при поиске вакансий. Пожалуйста, попробуйте позже.")
            log_info(f"Text search error for user {tg_user_id}: {e}", user_id=tg_user_id, query=query_text)
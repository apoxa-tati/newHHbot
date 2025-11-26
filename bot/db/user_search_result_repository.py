from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.exc import SQLAlchemyError
from bot.db.models import UserSearchResult, Vacancy
from typing import Optional, List
import logging


logger = logging.getLogger(__name__)


class UserSearchResultRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def bulk_create_user_results(
        self, 
        user_id: int, 
        search_query_id: int, 
        vacancy_ids: List[int]
    ) -> List[UserSearchResult]:
        """
        Bulk create user search results with positions
        """
        try:
            user_search_results = []
            
            for position, vacancy_id in enumerate(vacancy_ids, start=1):
                user_result = UserSearchResult(
                    user_id=user_id,
                    search_query_id=search_query_id,
                    vacancy_id=vacancy_id,
                    position=position
                )
                self.session.add(user_result)
                user_search_results.append(user_result)
            
            await self.session.commit()
            
            # Refresh objects to get their IDs
            for usr in user_search_results:
                await self.session.refresh(usr)
            
            return user_search_results
        except SQLAlchemyError as e:
            logger.error(f"Database error in bulk_create_user_results: {e}")
            await self.session.rollback()
            raise

    async def get_page_for_user_query(
        self, 
        user_id: int, 
        query_id: int, 
        offset: int, 
        limit: int
    ) -> List[UserSearchResult]:
        """
        Get paginated user search results for a specific query
        """
        try:
            result = await self.session.execute(
                select(UserSearchResult)
                .where(
                    UserSearchResult.user_id == user_id,
                    UserSearchResult.search_query_id == query_id
                )
                .order_by(UserSearchResult.position)
                .offset(offset)
                .limit(limit)
            )
            return result.scalars().all()
        except SQLAlchemyError as e:
            logger.error(f"Database error in get_page_for_user_query: {e}")
            raise

    async def get_vacancies_for_user_query(
        self, 
        user_id: int, 
        query_id: int, 
        offset: int = 0, 
        limit: int = 10
    ) -> List[dict]:
        """
        Get vacancies with details for a user's search query
        """
        try:
            # Join UserSearchResult with Vacancy to get full vacancy details
            result = await self.session.execute(
                select(UserSearchResult, Vacancy)
                .join(Vacancy, UserSearchResult.vacancy_id == Vacancy.id)
                .where(
                    UserSearchResult.user_id == user_id,
                    UserSearchResult.search_query_id == query_id
                )
                .order_by(UserSearchResult.position)
                .offset(offset)
                .limit(limit)
            )
            
            results = []
            for usr, vacancy in result.all():
                results.append({
                    'user_search_result': usr,
                    'vacancy': vacancy
                })
            
            return results
        except SQLAlchemyError as e:
            logger.error(f"Database error in get_vacancies_for_user_query: {e}")
            raise

    async def mark_vacancy_as_clicked(self, user_id: int, search_query_id: int, vacancy_id: int) -> bool:
        """
        Mark a specific vacancy as clicked by the user
        """
        try:
            result = await self.session.execute(
                select(UserSearchResult)
                .where(
                    UserSearchResult.user_id == user_id,
                    UserSearchResult.search_query_id == search_query_id,
                    UserSearchResult.vacancy_id == vacancy_id
                )
            )
            user_search_result = result.scalar_one_or_none()
            
            if user_search_result:
                user_search_result.clicked = 1
                await self.session.commit()
                return True
            
            return False
        except SQLAlchemyError as e:
            logger.error(f"Database error in mark_vacancy_as_clicked: {e}")
            await self.session.rollback()
            raise

    async def get_total_results_count(self, user_id: int, search_query_id: int) -> int:
        """
        Get total number of results for a user's search query
        """
        try:
            result = await self.session.execute(
                select(UserSearchResult)
                .where(
                    UserSearchResult.user_id == user_id,
                    UserSearchResult.search_query_id == search_query_id
                )
            )
            return len(result.scalars().all())
        except SQLAlchemyError as e:
            logger.error(f"Database error in get_total_results_count: {e}")
            raise
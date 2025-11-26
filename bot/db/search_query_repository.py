from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.exc import SQLAlchemyError
from bot.db.models import SearchQuery
from typing import Optional, List
import logging


logger = logging.getLogger(__name__)


class SearchQueryRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_search_query(
        self, 
        user_id: int, 
        query_text: str, 
        search_params: Optional[dict] = None,
        results_count: Optional[int] = None
    ) -> SearchQuery:
        """
        Create a new search query record
        """
        try:
            search_query = SearchQuery(
                user_id=user_id,
                query_text=query_text,
                search_params=search_params,
                results_count=results_count
            )
            self.session.add(search_query)
            await self.session.commit()
            await self.session.refresh(search_query)
            return search_query
        except SQLAlchemyError as e:
            logger.error(f"Database error in create_search_query: {e}")
            await self.session.rollback()
            raise

    async def get_latest_search_query_for_user(self, user_id: int) -> Optional[SearchQuery]:
        """
        Get the latest search query for a user
        """
        try:
            result = await self.session.execute(
                select(SearchQuery)
                .where(SearchQuery.user_id == user_id)
                .order_by(SearchQuery.created_at.desc())
                .limit(1)
            )
            return result.scalar_one_or_none()
        except SQLAlchemyError as e:
            logger.error(f"Database error in get_latest_search_query_for_user: {e}")
            raise

    async def get_search_query_by_id(self, search_query_id: int) -> Optional[SearchQuery]:
        """
        Get search query by ID
        """
        try:
            result = await self.session.execute(
                select(SearchQuery).where(SearchQuery.id == search_query_id)
            )
            return result.scalar_one_or_none()
        except SQLAlchemyError as e:
            logger.error(f"Database error in get_search_query_by_id: {e}")
            raise

    async def get_search_queries_for_user(self, user_id: int, limit: int = 10) -> List[SearchQuery]:
        """
        Get recent search queries for a user
        """
        try:
            result = await self.session.execute(
                select(SearchQuery)
                .where(SearchQuery.user_id == user_id)
                .order_by(SearchQuery.created_at.desc())
                .limit(limit)
            )
            return result.scalars().all()
        except SQLAlchemyError as e:
            logger.error(f"Database error in get_search_queries_for_user: {e}")
            raise
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.exc import SQLAlchemyError
from bot.db.models import Vacancy
from typing import Optional, List, Dict, Any
import logging


logger = logging.getLogger(__name__)


class VacancyRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def bulk_upsert_vacancies(self, vacancies_data: List[Dict[str, Any]]) -> List[Vacancy]:
        """
        Bulk upsert vacancies - insert if not exists, update if exists
        """
        try:
            upserted_vacancies = []
            
            for vacancy_data in vacancies_data:
                # Check if vacancy already exists
                result = await self.session.execute(
                    select(Vacancy).where(Vacancy.hh_vacancy_id == vacancy_data['hh_vacancy_id'])
                )
                existing_vacancy = result.scalar_one_or_none()
                
                if existing_vacancy:
                    # Update existing vacancy
                    existing_vacancy.title = vacancy_data.get('title', existing_vacancy.title)
                    existing_vacancy.company = vacancy_data.get('company', existing_vacancy.company)
                    existing_vacancy.city = vacancy_data.get('city', existing_vacancy.city)
                    existing_vacancy.salary_from = vacancy_data.get('salary_from', existing_vacancy.salary_from)
                    existing_vacancy.salary_to = vacancy_data.get('salary_to', existing_vacancy.salary_to)
                    existing_vacancy.url = vacancy_data.get('url', existing_vacancy.url)
                    existing_vacancy.raw_data = vacancy_data.get('raw_data', existing_vacancy.raw_data)
                else:
                    # Create new vacancy
                    vacancy = Vacancy(
                        hh_vacancy_id=vacancy_data['hh_vacancy_id'],
                        title=vacancy_data.get('title', ''),
                        company=vacancy_data.get('company'),
                        city=vacancy_data.get('city'),
                        salary_from=vacancy_data.get('salary_from'),
                        salary_to=vacancy_data.get('salary_to'),
                        url=vacancy_data.get('url'),
                        raw_data=vacancy_data.get('raw_data')
                    )
                    self.session.add(vacancy)
                    upserted_vacancies.append(vacancy)
            
            await self.session.commit()
            
            # Return all upserted vacancies
            return upserted_vacancies
        except SQLAlchemyError as e:
            logger.error(f"Database error in bulk_upsert_vacancies: {e}")
            await self.session.rollback()
            raise

    async def get_vacancy_by_hh_id(self, hh_vacancy_id: str) -> Optional[Vacancy]:
        """
        Get vacancy by HH.ru vacancy ID
        """
        try:
            result = await self.session.execute(
                select(Vacancy).where(Vacancy.hh_vacancy_id == hh_vacancy_id)
            )
            return result.scalar_one_or_none()
        except SQLAlchemyError as e:
            logger.error(f"Database error in get_vacancy_by_hh_id: {e}")
            raise

    async def get_vacancy_by_id(self, vacancy_id: int) -> Optional[Vacancy]:
        """
        Get vacancy by internal ID
        """
        try:
            result = await self.session.execute(
                select(Vacancy).where(Vacancy.id == vacancy_id)
            )
            return result.scalar_one_or_none()
        except SQLAlchemyError as e:
            logger.error(f"Database error in get_vacancy_by_id: {e}")
            raise

    async def get_vacancies_by_ids(self, vacancy_ids: List[int]) -> List[Vacancy]:
        """
        Get multiple vacancies by internal IDs
        """
        try:
            result = await self.session.execute(
                select(Vacancy).where(Vacancy.id.in_(vacancy_ids))
            )
            return result.scalars().all()
        except SQLAlchemyError as e:
            logger.error(f"Database error in get_vacancies_by_ids: {e}")
            raise
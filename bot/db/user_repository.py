from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.exc import SQLAlchemyError
from bot.db.models import User
from typing import Optional
import logging


logger = logging.getLogger(__name__)


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create_user(
        self,
        tg_user_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        language_code: Optional[str] = None
    ) -> User:
        """
        Получить существующего пользователя или создать нового
        """
        try:
            # Попытка найти существующего пользователя
            result = await self.session.execute(
                select(User).where(User.tg_user_id == tg_user_id)
            )
            user = result.scalar_one_or_none()

            if user:
                # Обновление информации о пользователе, если она изменилась
                user.username = username or user.username
                user.first_name = first_name or user.first_name
                user.last_name = last_name or user.last_name
                user.language_code = language_code or user.language_code
                user.is_active = 1  # Пометить как активный
            else:
                # Создание нового пользователя
                user = User(
                    tg_user_id=tg_user_id,
                    username=username,
                    first_name=first_name,
                    last_name=last_name,
                    language_code=language_code,
                    is_active=1
                )
                self.session.add(user)

            await self.session.commit()
            if user:
                await self.session.refresh(user)
            return user
        except SQLAlchemyError as e:
            logger.error(f"Ошибка базы данных в get_or_create_user: {e}")
            await self.session.rollback()
            raise

    async def get_user_by_tg_id(self, tg_user_id: int) -> Optional[User]:
        """
        Получить пользователя по ID пользователя в Telegram
        """
        try:
            result = await self.session.execute(
                select(User).where(User.tg_user_id == tg_user_id)
            )
            return result.scalar_one_or_none()
        except SQLAlchemyError as e:
            logger.error(f"Ошибка базы данных в get_user_by_tg_id: {e}")
            raise

    async def update_user_location(self, tg_user_id: int, city: str, hh_area_id: int) -> Optional[User]:
        """
        Обновить информацию о местоположении пользователя
        """
        try:
            result = await self.session.execute(
                select(User).where(User.tg_user_id == tg_user_id)
            )
            user = result.scalar_one_or_none()

            if user:
                user.city = city
                user.hh_area_id = hh_area_id
                await self.session.commit()
                await self.session.refresh(user)

            return user
        except SQLAlchemyError as e:
            logger.error(f"Ошибка базы данных в update_user_location: {e}")
            await self.session.rollback()
            raise

    async def update_user_preferences(self, tg_user_id: int, preferences: dict) -> Optional[User]:
        """
        Обновить предпочтения пользователя
        """
        try:
            result = await self.session.execute(
                select(User).where(User.tg_user_id == tg_user_id)
            )
            user = result.scalar_one_or_none()

            if user:
                if user.preferences:
                    user.preferences.update(preferences)
                else:
                    user.preferences = preferences
                await self.session.commit()
                await self.session.refresh(user)

            return user
        except SQLAlchemyError as e:
            logger.error(f"Ошибка базы данных в update_user_preferences: {e}")
            await self.session.rollback()
            raise

    async def update_user_profile(
        self,
        tg_user_id: int,
        desired_position: Optional[str] = None,
        experience_years: Optional[int] = None,
        skills: Optional[list] = None,
        level: Optional[str] = None,
        education: Optional[str] = None,
        profile_complete: Optional[int] = None,
        city: Optional[str] = None,
        min_salary: Optional[int] = None,
        remote_work: Optional[int] = None,
        direct_employers_only: Optional[int] = None,
        company_size: Optional[int] = None,
        top_companies_only: Optional[int] = None,
        employment_type: Optional[int] = None,
        vacancy_freshness_days: Optional[int] = None,
        metro_stations: Optional[list] = None
    ) -> Optional[User]:
        """
        Обновить профиль пользователя
        """
        try:
            result = await self.session.execute(
                select(User).where(User.tg_user_id == tg_user_id)
            )
            user = result.scalar_one_or_none()

            if user:
                if desired_position is not None:
                    user.desired_position = desired_position
                if experience_years is not None:
                    user.experience_years = experience_years
                if skills is not None:
                    user.skills = skills
                if level is not None:
                    user.level = level
                if education is not None:
                    user.education = education
                if profile_complete is not None:
                    user.profile_complete = profile_complete
                if city is not None:
                    user.city = city
                if min_salary is not None:
                    user.min_salary = min_salary
                if remote_work is not None:
                    user.remote_work = remote_work
                if direct_employers_only is not None:
                    user.direct_employers_only = direct_employers_only
                if company_size is not None:
                    user.company_size = company_size
                if top_companies_only is not None:
                    user.top_companies_only = top_companies_only
                if employment_type is not None:
                    user.employment_type = employment_type
                if vacancy_freshness_days is not None:
                    user.vacancy_freshness_days = vacancy_freshness_days
                if metro_stations is not None:
                    user.metro_stations = metro_stations

                await self.session.commit()
                await self.session.refresh(user)

            return user
        except SQLAlchemyError as e:
            logger.error(f"Ошибка базы данных в update_user_profile: {e}")
            await self.session.rollback()
            raise

    async def is_profile_complete(self, tg_user_id: int) -> bool:
        """
        Проверить, заполнен ли профиль пользователя
        """
        try:
            result = await self.session.execute(
                select(User).where(User.tg_user_id == tg_user_id)
            )
            user = result.scalar_one_or_none()

            if user:
                return bool(user.profile_complete)

            return False
        except SQLAlchemyError as e:
            logger.error(f"Ошибка базы данных в is_profile_complete: {e}")
            raise

    async def update_user_search_settings(self, tg_user_id: int, search_settings: dict) -> Optional[User]:
        """
        Обновить настройки поиска пользователя
        """
        try:
            result = await self.session.execute(
                select(User).where(User.tg_user_id == tg_user_id)
            )
            user = result.scalar_one_or_none()

            if user:
                if user.search_settings:
                    user.search_settings.update(search_settings)
                else:
                    user.search_settings = search_settings
                await self.session.commit()
                await self.session.refresh(user)

            return user
        except SQLAlchemyError as e:
            logger.error(f"Ошибка базы данных в update_user_search_settings: {e}")
            await self.session.rollback()
            raise

    async def update_user_llm_settings(self, tg_user_id: int, llm_settings: dict) -> Optional[User]:
        """
        Обновить настройки LLM пользователя
        """
        try:
            result = await self.session.execute(
                select(User).where(User.tg_user_id == tg_user_id)
            )
            user = result.scalar_one_or_none()

            if user:
                if user.llm_settings:
                    user.llm_settings.update(llm_settings)
                else:
                    user.llm_settings = llm_settings
                await self.session.commit()
                await self.session.refresh(user)

            return user
        except SQLAlchemyError as e:
            logger.error(f"Ошибка базы данных в update_user_llm_settings: {e}")
            await self.session.rollback()
            raise

    async def update_daily_subscription(self, tg_user_id: int, subscription_status: int) -> Optional[User]:
        """
        Обновить статус подписки на ежедневную рассылку
        """
        try:
            result = await self.session.execute(
                select(User).where(User.tg_user_id == tg_user_id)
            )
            user = result.scalar_one_or_none()

            if user:
                user.daily_subscription = subscription_status
                await self.session.commit()
                await self.session.refresh(user)

            return user
        except SQLAlchemyError as e:
            logger.error(f"Ошибка базы данных в update_daily_subscription: {e}")
            await self.session.rollback()
            raise

    async def update_user_resume(self, tg_user_id: int, resume_path: str, filename: str, mime_type: str, file_size: int) -> Optional[User]:
        """
        Обновить информацию о загруженном резюме пользователя
        """
        try:
            result = await self.session.execute(
                select(User).where(User.tg_user_id == tg_user_id)
            )
            user = result.scalar_one_or_none()

            if user:
                user.resume_path = resume_path
                user.resume_filename = filename
                user.resume_mime_type = mime_type
                user.resume_file_size = file_size
                await self.session.commit()
                await self.session.refresh(user)

            return user
        except SQLAlchemyError as e:
            logger.error(f"Ошибка базы данных в update_user_resume: {e}")
            await self.session.rollback()
            raise

    async def remove_user_resume(self, tg_user_id: int) -> Optional[User]:
        """
        Удалить информацию о загруженном резюме пользователя
        """
        try:
            result = await self.session.execute(
                select(User).where(User.tg_user_id == tg_user_id)
            )
            user = result.scalar_one_or_none()

            if user:
                user.resume_path = None
                user.resume_filename = None
                user.resume_mime_type = None
                user.resume_file_size = None
                await self.session.commit()
                await self.session.refresh(user)

            return user
        except SQLAlchemyError as e:
            logger.error(f"Ошибка базы данных в remove_user_resume: {e}")
            await self.session.rollback()
            raise

    async def get_users_for_daily_subscription(self) -> list[User]:
        """
        Получить всех пользователей, подписаных на ежедневную рассылку
        """
        try:
            result = await self.session.execute(
                select(User).where(User.daily_subscription == 1)
            )
            users = result.scalars().all()
            return users
        except SQLAlchemyError as e:
            logger.error(f"Ошибка базы данных в get_users_for_daily_subscription: {e}")
            raise
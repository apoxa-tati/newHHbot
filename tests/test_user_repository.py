import os
import sys
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

# Добавляем корневую директорию проекта в Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from bot.db.models import User
from bot.db.user_repository import UserRepository


class TestUserRepository:
    """Тесты для UserRepository"""

    @pytest.fixture
    def mock_session(self):
        """Фикстура для мока асинхронной сессии"""
        session = AsyncMock(spec=AsyncSession)
        session.commit = AsyncMock()
        session.rollback = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.fixture
    def repository(self, mock_session):
        """Фикстура для создания репозитория"""
        return UserRepository(mock_session)

    @pytest.fixture
    def sample_user_data(self):
        """Фикстура с тестовыми данными пользователя"""
        return {
            "tg_user_id": 123456789,
            "username": "test_user",
            "first_name": "Иван",
            "last_name": "Иванов",
            "language_code": "ru"
        }

    @pytest.fixture
    def sample_user(self, sample_user_data):
        """Фикстура с тестовым объектом User"""
        return User(
            id=1,
            **sample_user_data
        )

    # Тесты для get_or_create_user
    @pytest.mark.asyncio
    async def test_get_or_create_user_existing_user(self, repository, mock_session, sample_user):
        """Тест получения существующего пользователя"""
        # Arrange
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_or_create_user(
            tg_user_id=123456789,
            username="updated_username",
            first_name="Петр"
        )

        # Assert
        mock_session.execute.assert_awaited_once()
        assert result == sample_user
        # Проверяем что пользователь обновлен
        assert sample_user.username == "updated_username"
        assert sample_user.first_name == "Петр"
        assert sample_user.is_active == 1
        mock_session.commit.assert_awaited_once()
        mock_session.refresh.assert_awaited_once_with(sample_user)

    @pytest.mark.asyncio
    async def test_get_or_create_user_new_user(self, repository, mock_session):
        """Тест создания нового пользователя"""
        # Arrange
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        user_data = {
            "tg_user_id": 987654321,
            "username": "new_user",
            "first_name": "Мария",
            "last_name": "Петрова",
            "language_code": "ru"
        }

        # Act
        result = await repository.get_or_create_user(**user_data)

        # Assert
        mock_session.execute.assert_awaited_once()
        mock_session.add.assert_called_once()
        added_user = mock_session.add.call_args[0][0]
        assert isinstance(added_user, User)
        assert added_user.tg_user_id == user_data["tg_user_id"]
        assert added_user.username == user_data["username"]
        assert added_user.first_name == user_data["first_name"]
        assert added_user.is_active == 1
        mock_session.commit.assert_awaited_once()
        mock_session.refresh.assert_awaited_once_with(added_user)

    @pytest.mark.asyncio
    async def test_get_or_create_user_database_error(self, repository, mock_session):
        """Тест обработки ошибки базы данных при создании пользователя"""
        # Arrange
        # Создаем мок для существующего пользователя
        existing_user = User(id=1, tg_user_id=123456789, username="test", first_name="Test")

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = existing_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        mock_session.commit.side_effect = SQLAlchemyError("Database error")

        # Act & Assert
        with pytest.raises(SQLAlchemyError):
            await repository.get_or_create_user(tg_user_id=123456789)

        mock_session.rollback.assert_awaited_once()

    # Тесты для get_user_by_tg_id
    @pytest.mark.asyncio
    async def test_get_user_by_tg_id_found(self, repository, mock_session, sample_user):
        """Тест получения пользователя по tg_id (найден)"""
        # Arrange
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_user_by_tg_id(123456789)

        # Assert
        assert result == sample_user
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_user_by_tg_id_not_found(self, repository, mock_session):
        """Тест получения пользователя по tg_id (не найден)"""
        # Arrange
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_user_by_tg_id(999999999)

        # Assert
        assert result is None
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_user_by_tg_id_database_error(self, repository, mock_session):
        """Тест обработки ошибки базы данных при получении пользователя"""
        # Arrange
        mock_session.execute.side_effect = SQLAlchemyError("Query failed")

        # Act & Assert
        with pytest.raises(SQLAlchemyError):
            await repository.get_user_by_tg_id(123456789)

    # Тесты для update_user_location
    @pytest.mark.asyncio
    async def test_update_user_location_success(self, repository, mock_session, sample_user):
        """Тест успешного обновления местоположения пользователя"""
        # Arrange
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        city = "Москва"
        hh_area_id = 1

        # Act
        result = await repository.update_user_location(123456789, city, hh_area_id)

        # Assert
        assert result == sample_user
        assert sample_user.city == city
        assert sample_user.hh_area_id == hh_area_id
        mock_session.commit.assert_awaited_once()
        mock_session.refresh.assert_awaited_once_with(sample_user)

    @pytest.mark.asyncio
    async def test_update_user_location_user_not_found(self, repository, mock_session):
        """Тест обновления местоположения несуществующего пользователя"""
        # Arrange
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.update_user_location(999999999, "Москва", 1)

        # Assert
        assert result is None
        mock_session.commit.assert_not_awaited()

    # Тесты для update_user_preferences
    @pytest.mark.asyncio
    async def test_update_user_preferences_new_preferences(self, repository, mock_session, sample_user):
        """Тест обновления предпочтений (новые предпочтения)"""
        # Arrange
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        preferences = {"theme": "dark", "notifications": True}

        # Act
        result = await repository.update_user_preferences(123456789, preferences)

        # Assert
        assert result == sample_user
        assert sample_user.preferences == preferences
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_update_user_preferences_merge_existing(self, repository, mock_session):
        """Тест обновления предпочтений (объединение с существующими)"""
        # Arrange
        existing_user = User(
            id=1,
            tg_user_id=123456789,
            preferences={"theme": "light", "language": "ru"}
        )

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = existing_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        new_preferences = {"theme": "dark", "notifications": True}

        # Act
        result = await repository.update_user_preferences(123456789, new_preferences)

        # Assert
        assert result == existing_user
        assert existing_user.preferences == {"theme": "dark", "language": "ru", "notifications": True}
        mock_session.commit.assert_awaited_once()

    # Тесты для update_user_profile
    @pytest.mark.asyncio
    async def test_update_user_profile_partial_update(self, repository, mock_session, sample_user):
        """Тест частичного обновления профиля пользователя"""
        # Arrange
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        update_data = {
            "desired_position": "Python Developer",
            "experience_years": 3,
            "skills": ["Python", "Django"],
            "min_salary": 150000
        }

        # Act
        result = await repository.update_user_profile(123456789, **update_data)

        # Assert
        assert result == sample_user
        assert sample_user.desired_position == "Python Developer"
        assert sample_user.experience_years == 3
        assert sample_user.skills == ["Python", "Django"]
        assert sample_user.min_salary == 150000
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_update_user_profile_complete_update(self, repository, mock_session):
        """Тест полного обновления профиля пользователя"""
        # Arrange
        existing_user = User(
            id=1,
            tg_user_id=123456789,
            desired_position="Developer",
            experience_years=2
        )

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = existing_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        complete_update_data = {
            "desired_position": "Senior Python Developer",
            "experience_years": 5,
            "skills": ["Python", "FastAPI", "PostgreSQL"],
            "level": "senior",
            "education": "Высшее",
            "profile_complete": 1,
            "city": "Санкт-Петербург",
            "min_salary": 200000,
            "remote_work": 1,
            "direct_employers_only": 0,
            "company_size": 2,
            "top_companies_only": 1,
            "employment_type": 1,
            "vacancy_freshness_days": 7,
            "metro_stations": ["Невский проспект", "Гостиный двор"]
        }

        # Act
        result = await repository.update_user_profile(123456789, **complete_update_data)

        # Assert
        assert result == existing_user
        for key, value in complete_update_data.items():
            assert getattr(existing_user, key) == value
        mock_session.commit.assert_awaited_once()

    # Тесты для is_profile_complete
    @pytest.mark.asyncio
    async def test_is_profile_complete_true(self, repository, mock_session):
        """Тест проверки заполненности профиля (заполнен)"""
        # Arrange
        complete_user = User(id=1, tg_user_id=123456789, profile_complete=1)
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = complete_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.is_profile_complete(123456789)

        # Assert
        assert result is True

    @pytest.mark.asyncio
    async def test_is_profile_complete_false(self, repository, mock_session):
        """Тест проверки заполненности профиля (не заполнен)"""
        # Arrange
        incomplete_user = User(id=1, tg_user_id=123456789, profile_complete=0)
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = incomplete_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.is_profile_complete(123456789)

        # Assert
        assert result is False

    @pytest.mark.asyncio
    async def test_is_profile_complete_user_not_found(self, repository, mock_session):
        """Тест проверки заполненности профиля (пользователь не найден)"""
        # Arrange
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.is_profile_complete(999999999)

        # Assert
        assert result is False

    # Тесты для update_user_search_settings
    @pytest.mark.asyncio
    async def test_update_user_search_settings_new_settings(self, repository, mock_session, sample_user):
        """Тест обновления настроек поиска (новые настройки)"""
        # Arrange
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        search_settings = {"salary_min": 150000, "remote": True, "experience": "middle"}

        # Act
        result = await repository.update_user_search_settings(123456789, search_settings)

        # Assert
        assert result == sample_user
        assert sample_user.search_settings == search_settings
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_update_user_search_settings_merge_existing(self, repository, mock_session):
        """Тест обновления настроек поиска (объединение с существующими)"""
        # Arrange
        existing_user = User(
            id=1,
            tg_user_id=123456789,
            search_settings={"salary_min": 100000, "area": 66}
        )

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = existing_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        new_settings = {"salary_min": 150000, "remote": True}

        # Act
        result = await repository.update_user_search_settings(123456789, new_settings)

        # Assert
        assert result == existing_user
        assert existing_user.search_settings == {"salary_min": 150000, "area": 66, "remote": True}
        mock_session.commit.assert_awaited_once()

    # Тесты для update_user_llm_settings
    @pytest.mark.asyncio
    async def test_update_user_llm_settings(self, repository, mock_session, sample_user):
        """Тест обновления LLM настроек пользователя"""
        # Arrange
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        llm_settings = {"model": "gpt-4", "temperature": 0.7, "max_tokens": 1000}

        # Act
        result = await repository.update_user_llm_settings(123456789, llm_settings)

        # Assert
        assert result == sample_user
        assert sample_user.llm_settings == llm_settings
        mock_session.commit.assert_awaited_once()

    # Тесты для update_daily_subscription
    @pytest.mark.asyncio
    async def test_update_daily_subscription_enable(self, repository, mock_session, sample_user):
        """Тест включения ежедневной подписки"""
        # Arrange
        sample_user.daily_subscription = 0  # Изначально отключена
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.update_daily_subscription(123456789, 1)

        # Assert
        assert result == sample_user
        assert sample_user.daily_subscription == 1
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_update_daily_subscription_disable(self, repository, mock_session, sample_user):
        """Тест отключения ежедневной подписки"""
        # Arrange
        sample_user.daily_subscription = 1  # Изначально включена
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.update_daily_subscription(123456789, 0)

        # Assert
        assert result == sample_user
        assert sample_user.daily_subscription == 0
        mock_session.commit.assert_awaited_once()

    # Тесты для update_user_resume
    @pytest.mark.asyncio
    async def test_update_user_resume_success(self, repository, mock_session, sample_user):
        """Тест успешного обновления информации о резюме"""
        # Arrange
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        resume_data = {
            "resume_path": "/resumes/user1.pdf",
            "filename": "resume.pdf",
            "mime_type": "application/pdf",
            "file_size": 1024000
        }

        # Act
        result = await repository.update_user_resume(123456789, **resume_data)

        # Assert
        assert result == sample_user
        assert sample_user.resume_path == resume_data["resume_path"]
        assert sample_user.resume_filename == resume_data["filename"]
        assert sample_user.resume_mime_type == resume_data["mime_type"]
        assert sample_user.resume_file_size == resume_data["file_size"]
        mock_session.commit.assert_awaited_once()

    # Тесты для remove_user_resume
    @pytest.mark.asyncio
    async def test_remove_user_resume_success(self, repository, mock_session, sample_user):
        """Тест успешного удаления информации о резюме"""
        # Arrange
        sample_user.resume_path = "/resumes/user1.pdf"
        sample_user.resume_filename = "resume.pdf"
        sample_user.resume_mime_type = "application/pdf"
        sample_user.resume_file_size = 1024000

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.remove_user_resume(123456789)

        # Assert
        assert result == sample_user
        assert sample_user.resume_path is None
        assert sample_user.resume_filename is None
        assert sample_user.resume_mime_type is None
        assert sample_user.resume_file_size is None
        mock_session.commit.assert_awaited_once()

    # Тесты для get_users_for_daily_subscription
    @pytest.mark.asyncio
    async def test_get_users_for_daily_subscription_found(self, repository, mock_session):
        """Тест получения пользователей с активной подпиской"""
        # Arrange
        subscribed_users = [
            User(id=1, tg_user_id=111, daily_subscription=1),
            User(id=2, tg_user_id=222, daily_subscription=1),
            User(id=3, tg_user_id=333, daily_subscription=1)
        ]

        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = subscribed_users

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_users_for_daily_subscription()

        # Assert
        assert result == subscribed_users
        assert len(result) == 3
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_users_for_daily_subscription_empty(self, repository, mock_session):
        """Тест получения пользователей с активной подпиской (пустой результат)"""
        # Arrange
        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = []

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_users_for_daily_subscription()

        # Assert
        assert result == []
        mock_session.execute.assert_awaited_once()


class TestUserRepositoryEdgeCases:
    """Тесты граничных случаев для UserRepository"""

    @pytest.fixture
    def mock_session(self):
        session = AsyncMock(spec=AsyncSession)
        session.commit = AsyncMock()
        session.rollback = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.fixture
    def repository(self, mock_session):
        return UserRepository(mock_session)

    @pytest.fixture
    def sample_user_data(self):
        """Фикстура с тестовыми данными пользователя"""
        return {
            "tg_user_id": 123456789,
            "username": "test_user",
            "first_name": "Иван",
            "last_name": "Иванов",
            "language_code": "ru"
        }

    @pytest.fixture
    def sample_user(self, sample_user_data):
        """Фикстура с тестовым объектом User"""
        return User(
            id=1,
            **sample_user_data
        )

    @pytest.mark.asyncio
    async def test_update_user_profile_none_values(self, repository, mock_session):
        """Тест обновления профиля с None значениями"""
        # Arrange
        existing_user = User(
            id=1,
            tg_user_id=123456789,
            desired_position="Developer",
            experience_years=3
        )

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = existing_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act - передаем только None значения
        result = await repository.update_user_profile(
            123456789,
            desired_position=None,
            experience_years=None
        )

        # Assert - значения не должны измениться
        assert result == existing_user
        assert existing_user.desired_position == "Developer"
        assert existing_user.experience_years == 3
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_update_preferences_empty_dict(self, repository, mock_session, sample_user):
        """Тест обновления предпочтений пустым словарем"""
        # Arrange
        sample_user.preferences = {"existing": "value"}
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.update_user_preferences(123456789, {})

        # Assert
        assert result == sample_user
        assert sample_user.preferences == {"existing": "value"}  # Не изменилось
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_or_create_user_minimal_data(self, repository, mock_session):
        """Тест создания пользователя с минимальными данными"""
        # Arrange
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act - только обязательный tg_user_id
        result = await repository.get_or_create_user(tg_user_id=123456789)

        # Assert
        mock_session.add.assert_called_once()
        added_user = mock_session.add.call_args[0][0]
        assert added_user.tg_user_id == 123456789
        assert added_user.username is None
        assert added_user.first_name is None
        assert added_user.last_name is None
        assert added_user.language_code is None
        assert added_user.is_active == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

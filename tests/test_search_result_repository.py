import os
import sys
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

# Добавляем корневую директорию проекта в Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from bot.db.models import UserSearchResult, Vacancy
from bot.db.user_search_result_repository import UserSearchResultRepository


class TestUserSearchResultRepository:
    """Тесты для UserSearchResultRepository"""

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
        return UserSearchResultRepository(mock_session)

    @pytest.fixture
    def sample_user_search_result(self):
        """Фикстура с тестовым объектом UserSearchResult"""
        return UserSearchResult(
            id=1,
            user_id=1,
            search_query_id=1,
            vacancy_id=1,
            position=1,
            clicked=0
        )

    @pytest.fixture
    def sample_vacancy(self):
        """Фикстура с тестовым объектом Vacancy"""
        return Vacancy(
            id=1,
            hh_vacancy_id="hh_123",
            title="Python Developer",
            company="TechCorp",
            city="Нижний Новгород",
            salary_from=120000,
            salary_to=180000,
            url="https://hh.ru/vacancy/123"
        )

    # Тесты для bulk_create_user_results
    @pytest.mark.asyncio
    async def test_bulk_create_user_results_success(self, repository, mock_session):
        """Тест успешного массового создания результатов поиска"""
        # Arrange
        user_id = 1
        search_query_id = 1
        vacancy_ids = [1, 2, 3, 4, 5]

        # Act
        result = await repository.bulk_create_user_results(user_id, search_query_id, vacancy_ids)

        # Assert
        assert len(result) == 5
        assert mock_session.add.call_count == 5
        mock_session.commit.assert_awaited_once()

        # Проверяем что refresh вызывался для каждого объекта
        assert mock_session.refresh.await_count == 5

        # Проверяем позиции и основные поля
        for i, usr in enumerate(result, start=1):
            assert usr.user_id == user_id
            assert usr.search_query_id == search_query_id
            assert usr.vacancy_id == vacancy_ids[i-1]
            assert usr.position == i
            # clicked может быть 0 (по умолчанию) или None (если не установлен)
            # Проверяем что это не True/1 (не кликнуто)
            assert usr.clicked != 1

    @pytest.mark.asyncio
    async def test_bulk_create_user_results_empty_list(self, repository, mock_session):
        """Тест массового создания с пустым списком вакансий"""
        # Arrange
        user_id = 1
        search_query_id = 1
        vacancy_ids = []

        # Act
        result = await repository.bulk_create_user_results(user_id, search_query_id, vacancy_ids)

        # Assert
        assert result == []
        mock_session.add.assert_not_called()
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_bulk_create_user_results_database_error(self, repository, mock_session):
        """Тест обработки ошибки базы данных при массовом создании"""
        # Arrange
        user_id = 1
        search_query_id = 1
        vacancy_ids = [1, 2, 3]

        mock_session.commit.side_effect = SQLAlchemyError("Database error")

        # Act & Assert
        with pytest.raises(SQLAlchemyError):
            await repository.bulk_create_user_results(user_id, search_query_id, vacancy_ids)

        mock_session.rollback.assert_awaited_once()

    # Тесты для get_page_for_user_query
    @pytest.mark.asyncio
    async def test_get_page_for_user_query_success(self, repository, mock_session):
        """Тест успешного получения страницы результатов"""
        # Arrange
        user_id = 1
        query_id = 1
        offset = 0
        limit = 10

        search_results = [
            UserSearchResult(id=1, user_id=user_id, search_query_id=query_id, position=1),
            UserSearchResult(id=2, user_id=user_id, search_query_id=query_id, position=2),
            UserSearchResult(id=3, user_id=user_id, search_query_id=query_id, position=3)
        ]

        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = search_results

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_page_for_user_query(user_id, query_id, offset, limit)

        # Assert
        assert result == search_results
        assert len(result) == 3
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_page_for_user_query_with_offset(self, repository, mock_session):
        """Тест получения страницы с offset"""
        # Arrange
        user_id = 1
        query_id = 1
        offset = 5
        limit = 10

        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = []

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_page_for_user_query(user_id, query_id, offset, limit)

        # Assert
        assert result == []
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_page_for_user_query_database_error(self, repository, mock_session):
        """Тест обработки ошибки базы данных при получении страницы"""
        # Arrange
        user_id = 1
        query_id = 1
        offset = 0
        limit = 10

        mock_session.execute.side_effect = SQLAlchemyError("Query failed")

        # Act & Assert
        with pytest.raises(SQLAlchemyError):
            await repository.get_page_for_user_query(user_id, query_id, offset, limit)

    # Тесты для get_vacancies_for_user_query
    @pytest.mark.asyncio
    async def test_get_vacancies_for_user_query_success(self, repository, mock_session, sample_user_search_result, sample_vacancy):
        """Тест успешного получения вакансий с деталями"""
        # Arrange
        user_id = 1
        query_id = 1
        offset = 0
        limit = 10

        # Создаем мок для результата join запроса
        mock_result_rows = [
            (sample_user_search_result, sample_vacancy),
            (UserSearchResult(id=2, user_id=user_id, search_query_id=query_id, position=2),
             Vacancy(id=2, hh_vacancy_id="hh_456", title="Backend Developer", company="AnotherCorp"))
        ]

        mock_execute_result = MagicMock()
        mock_execute_result.all.return_value = mock_result_rows

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_vacancies_for_user_query(user_id, query_id, offset, limit)

        # Assert
        assert len(result) == 2
        assert result[0]['user_search_result'] == sample_user_search_result
        assert result[0]['vacancy'] == sample_vacancy
        assert result[1]['user_search_result'].id == 2
        assert result[1]['vacancy'].title == "Backend Developer"
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_vacancies_for_user_query_empty(self, repository, mock_session):
        """Тест получения вакансий с деталями (пустой результат)"""
        # Arrange
        user_id = 1
        query_id = 1

        mock_execute_result = MagicMock()
        mock_execute_result.all.return_value = []

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_vacancies_for_user_query(user_id, query_id)

        # Assert
        assert result == []
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_vacancies_for_user_query_with_pagination(self, repository, mock_session):
        """Тест получения вакансий с пагинацией"""
        # Arrange
        user_id = 1
        query_id = 1
        offset = 10
        limit = 5

        mock_execute_result = MagicMock()
        mock_execute_result.all.return_value = []

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_vacancies_for_user_query(user_id, query_id, offset, limit)

        # Assert
        assert result == []
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_vacancies_for_user_query_database_error(self, repository, mock_session):
        """Тест обработки ошибки базы данных при получении вакансий"""
        # Arrange
        user_id = 1
        query_id = 1

        mock_session.execute.side_effect = SQLAlchemyError("Query failed")

        # Act & Assert
        with pytest.raises(SQLAlchemyError):
            await repository.get_vacancies_for_user_query(user_id, query_id)

    # Тесты для mark_vacancy_as_clicked
    @pytest.mark.asyncio
    async def test_mark_vacancy_as_clicked_success(self, repository, mock_session, sample_user_search_result):
        """Тест успешного пометки вакансии как кликнутой"""
        # Arrange
        user_id = 1
        search_query_id = 1
        vacancy_id = 1

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_user_search_result
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.mark_vacancy_as_clicked(user_id, search_query_id, vacancy_id)

        # Assert
        assert result is True
        assert sample_user_search_result.clicked == 1
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_mark_vacancy_as_clicked_not_found(self, repository, mock_session):
        """Тест пометки несуществующей вакансии как кликнутой"""
        # Arrange
        user_id = 1
        search_query_id = 1
        vacancy_id = 999

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.mark_vacancy_as_clicked(user_id, search_query_id, vacancy_id)

        # Assert
        assert result is False
        mock_session.commit.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_mark_vacancy_as_clicked_database_error(self, repository, mock_session):
        """Тест обработки ошибки базы данных при пометке вакансии"""
        # Arrange
        user_id = 1
        search_query_id = 1
        vacancy_id = 1

        sample_result = UserSearchResult(id=1, user_id=user_id, search_query_id=search_query_id, vacancy_id=vacancy_id)

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_result
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        mock_session.commit.side_effect = SQLAlchemyError("Database error")

        # Act & Assert
        with pytest.raises(SQLAlchemyError):
            await repository.mark_vacancy_as_clicked(user_id, search_query_id, vacancy_id)

        mock_session.rollback.assert_awaited_once()

    # Тесты для get_total_results_count
    @pytest.mark.asyncio
    async def test_get_total_results_count_success(self, repository, mock_session):
        """Тест успешного получения общего количества результатов"""
        # Arrange
        user_id = 1
        search_query_id = 1

        search_results = [
            UserSearchResult(id=1, user_id=user_id, search_query_id=search_query_id),
            UserSearchResult(id=2, user_id=user_id, search_query_id=search_query_id),
            UserSearchResult(id=3, user_id=user_id, search_query_id=search_query_id)
        ]

        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = search_results

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_total_results_count(user_id, search_query_id)

        # Assert
        assert result == 3
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_total_results_count_zero(self, repository, mock_session):
        """Тест получения общего количества результатов (ноль)"""
        # Arrange
        user_id = 1
        search_query_id = 1

        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = []

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_total_results_count(user_id, search_query_id)

        # Assert
        assert result == 0
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_total_results_count_database_error(self, repository, mock_session):
        """Тест обработки ошибки базы данных при получении количества"""
        # Arrange
        user_id = 1
        search_query_id = 1

        mock_session.execute.side_effect = SQLAlchemyError("Query failed")

        # Act & Assert
        with pytest.raises(SQLAlchemyError):
            await repository.get_total_results_count(user_id, search_query_id)


class TestUserSearchResultRepositoryEdgeCases:
    """Тесты граничных случаев для UserSearchResultRepository"""

    @pytest.fixture
    def mock_session(self):
        session = AsyncMock(spec=AsyncSession)
        session.commit = AsyncMock()
        session.rollback = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.fixture
    def repository(self, mock_session):
        return UserSearchResultRepository(mock_session)

    @pytest.mark.asyncio
    async def test_bulk_create_single_vacancy(self, repository, mock_session):
        """Тест массового создания с одной вакансией"""
        # Arrange
        user_id = 1
        search_query_id = 1
        vacancy_ids = [42]

        # Act
        result = await repository.bulk_create_user_results(user_id, search_query_id, vacancy_ids)

        # Assert
        assert len(result) == 1
        assert result[0].vacancy_id == 42
        assert result[0].position == 1
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_page_with_large_offset(self, repository, mock_session):
        """Тест получения страницы с большим offset"""
        # Arrange
        user_id = 1
        query_id = 1
        offset = 1000
        limit = 10

        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = []

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_page_for_user_query(user_id, query_id, offset, limit)

        # Assert
        assert result == []
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_mark_vacancy_already_clicked(self, repository, mock_session):
        """Тест пометки уже кликнутой вакансии"""
        # Arrange
        user_id = 1
        search_query_id = 1
        vacancy_id = 1

        already_clicked_result = UserSearchResult(
            id=1,
            user_id=user_id,
            search_query_id=search_query_id,
            vacancy_id=vacancy_id,
            clicked=1  # Уже кликнута
        )

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = already_clicked_result
        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.mark_vacancy_as_clicked(user_id, search_query_id, vacancy_id)

        # Assert
        assert result is True
        assert already_clicked_result.clicked == 1  # Остается 1
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_vacancies_default_pagination(self, repository, mock_session):
        """Тест получения вакансий с пагинацией по умолчанию"""
        # Arrange
        user_id = 1
        query_id = 1

        mock_execute_result = MagicMock()
        mock_execute_result.all.return_value = []

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_vacancies_for_user_query(user_id, query_id)

        # Assert
        assert result == []
        mock_session.execute.assert_awaited_once()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

import os
import sys
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

# Добавляем корневую директорию проекта в Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from bot.db.models import SearchQuery
from bot.db.search_query_repository import SearchQueryRepository


class TestSearchQueryRepository:
    """Тесты для SearchQueryRepository"""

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
        return SearchQueryRepository(mock_session)

    @pytest.fixture
    def sample_search_query_data(self):
        """Фикстура с тестовыми данными поискового запроса"""
        return {
            "user_id": 1,
            "query_text": "Python разработчик Нижний Новгород",
            "search_params": {
                "text": "Python",
                "area": 66,
                "salary": 120000,
                "experience": "between1And3"
            },
            "results_count": 25
        }

    @pytest.fixture
    def sample_search_query(self, sample_search_query_data):
        """Фикстура с тестовым объектом SearchQuery"""
        return SearchQuery(
            id=1,
            **sample_search_query_data
        )

    @pytest.mark.asyncio
    async def test_create_search_query_success(self, repository, mock_session, sample_search_query_data):
        """Тест успешного создания поискового запроса"""
        # Act
        result = await repository.create_search_query(**sample_search_query_data)

        # Assert
        mock_session.add.assert_called_once()
        added_query = mock_session.add.call_args[0][0]
        assert isinstance(added_query, SearchQuery)
        assert added_query.user_id == sample_search_query_data["user_id"]
        assert added_query.query_text == sample_search_query_data["query_text"]
        mock_session.commit.assert_awaited_once()
        mock_session.refresh.assert_awaited_once_with(added_query)

    @pytest.mark.asyncio
    async def test_create_search_query_with_minimal_data(self, repository, mock_session):
        """Тест создания поискового запроса с минимальными данными"""
        # Arrange
        user_id = 1
        query_text = "Python developer"

        # Act
        result = await repository.create_search_query(
            user_id=user_id,
            query_text=query_text
        )

        # Assert
        mock_session.add.assert_called_once()
        added_query = mock_session.add.call_args[0][0]
        assert added_query.user_id == user_id
        assert added_query.query_text == query_text
        assert added_query.search_params is None
        assert added_query.results_count is None
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_create_search_query_database_error(self, repository, mock_session, sample_search_query_data):
        """Тест обработки ошибки базы данных при создании запроса"""
        # Arrange
        mock_session.commit.side_effect = SQLAlchemyError("Database connection failed")

        # Act & Assert
        with pytest.raises(SQLAlchemyError):
            await repository.create_search_query(**sample_search_query_data)

        mock_session.rollback.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_latest_search_query_for_user_success(self, repository, mock_session, sample_search_query):
        """Тест успешного получения последнего поискового запроса пользователя"""
        # Arrange
        user_id = 1

        # Создаем правильный мок для execute
        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_search_query

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_latest_search_query_for_user(user_id)

        # Assert
        mock_session.execute.assert_awaited_once()
        assert result == sample_search_query

    @pytest.mark.asyncio
    async def test_get_latest_search_query_for_user_not_found(self, repository, mock_session):
        """Тест получения последнего запроса когда у пользователя нет запросов"""
        # Arrange
        user_id = 999

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = None

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_latest_search_query_for_user(user_id)

        # Assert
        assert result is None
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_latest_search_query_for_user_database_error(self, repository, mock_session):
        """Тест обработки ошибки базы данных при получении последнего запроса"""
        # Arrange
        user_id = 1
        mock_session.execute.side_effect = SQLAlchemyError("Query failed")

        # Act & Assert
        with pytest.raises(SQLAlchemyError):
            await repository.get_latest_search_query_for_user(user_id)

    @pytest.mark.asyncio
    async def test_get_search_query_by_id_success(self, repository, mock_session, sample_search_query):
        """Тест успешного получения поискового запроса по ID"""
        # Arrange
        search_query_id = 1

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = sample_search_query

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_search_query_by_id(search_query_id)

        # Assert
        mock_session.execute.assert_awaited_once()
        assert result == sample_search_query

    @pytest.mark.asyncio
    async def test_get_search_query_by_id_not_found(self, repository, mock_session):
        """Тест получения запроса по несуществующему ID"""
        # Arrange
        search_query_id = 999

        mock_execute_result = MagicMock()
        mock_execute_result.scalar_one_or_none.return_value = None

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_search_query_by_id(search_query_id)

        # Assert
        assert result is None
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_search_queries_for_user_success(self, repository, mock_session):
        """Тест успешного получения списка поисковых запросов пользователя"""
        # Arrange
        user_id = 1
        limit = 5
        search_queries = [
            SearchQuery(id=1, user_id=user_id, query_text="Query 1"),
            SearchQuery(id=2, user_id=user_id, query_text="Query 2"),
            SearchQuery(id=3, user_id=user_id, query_text="Query 3"),
        ]

        # Правильно настраиваем моки для цепочки вызовов
        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = search_queries

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_search_queries_for_user(user_id, limit)

        # Assert
        mock_session.execute.assert_awaited_once()
        assert result == search_queries
        assert len(result) == 3

    @pytest.mark.asyncio
    async def test_get_search_queries_for_user_empty(self, repository, mock_session):
        """Тест получения пустого списка запросов пользователя"""
        # Arrange
        user_id = 999

        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = []

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_search_queries_for_user(user_id)

        # Assert
        assert result == []
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_search_queries_for_user_with_custom_limit(self, repository, mock_session):
        """Тест получения запросов пользователя с кастомным лимитом"""
        # Arrange
        user_id = 1
        limit = 3

        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = []

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_search_queries_for_user(user_id, limit)

        # Assert
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_search_queries_for_user_default_limit(self, repository, mock_session):
        """Тест получения запросов пользователя с лимитом по умолчанию"""
        # Arrange
        user_id = 1

        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = []

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_search_queries_for_user(user_id)

        # Assert
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_search_queries_for_user_database_error(self, repository, mock_session):
        """Тест обработки ошибки базы данных при получении списка запросов"""
        # Arrange
        user_id = 1
        mock_session.execute.side_effect = SQLAlchemyError("Query failed")

        # Act & Assert
        with pytest.raises(SQLAlchemyError):
            await repository.get_search_queries_for_user(user_id)


class TestSearchQueryRepositoryEdgeCases:
    """Тесты граничных случаев для SearchQueryRepository"""

    @pytest.fixture
    def mock_session(self):
        session = AsyncMock(spec=AsyncSession)
        session.commit = AsyncMock()
        session.rollback = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.fixture
    def repository(self, mock_session):
        return SearchQueryRepository(mock_session)

    @pytest.mark.asyncio
    async def test_create_search_query_with_none_values(self, repository, mock_session):
        """Тест создания запроса с явными None значениями"""
        # Act
        result = await repository.create_search_query(
            user_id=1,
            query_text="Test query",
            search_params=None,
            results_count=None
        )

        # Assert
        mock_session.add.assert_called_once()
        added_query = mock_session.add.call_args[0][0]
        assert added_query.search_params is None
        assert added_query.results_count is None
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_create_search_query_with_empty_params(self, repository, mock_session):
        """Тест создания запроса с пустыми параметрами"""
        # Act
        result = await repository.create_search_query(
            user_id=1,
            query_text="Test query",
            search_params={},
            results_count=0
        )

        # Assert
        mock_session.add.assert_called_once()
        added_query = mock_session.add.call_args[0][0]
        assert added_query.search_params == {}
        assert added_query.results_count == 0

    @pytest.mark.asyncio
    async def test_get_search_queries_with_zero_limit(self, repository, mock_session):
        """Тест получения запросов с лимитом 0"""
        # Arrange
        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = []

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_search_queries_for_user(1, limit=0)

        # Assert
        mock_session.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_search_queries_with_negative_limit(self, repository, mock_session):
        """Тест получения запросов с отрицательным лимитом"""
        # Arrange
        mock_scalars_result = MagicMock()
        mock_scalars_result.all.return_value = []

        mock_execute_result = MagicMock()
        mock_execute_result.scalars.return_value = mock_scalars_result

        mock_session.execute = AsyncMock(return_value=mock_execute_result)

        # Act
        result = await repository.get_search_queries_for_user(1, limit=-5)

        # Assert
        mock_session.execute.assert_awaited_once()


# Временно отключим интеграционные тесты, чтобы сосредоточиться на unit-тестах
# class TestSearchQueryRepositoryIntegration:
#     """Интеграционные тесты SearchQueryRepository с реальной базой данных"""

#     # Эти тесты требуют дополнительной настройки и могут быть добавлены позже


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

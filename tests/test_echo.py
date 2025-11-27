from unittest.mock import AsyncMock, Mock, patch

import pytest
from aiogram.types import Message, User

from bot.handlers.echo import echo_message


class TestEchoMessage:
    """Тесты для обработки текстовых сообщений как поисковых запросов"""

    @pytest.fixture
    def mock_message(self):
        """Мок сообщения"""
        message = Mock(spec=Message)
        message.from_user = Mock(spec=User)
        message.from_user.id = 123456
        message.text = "Python разработчик"
        message.answer = AsyncMock()
        return message

    @pytest.mark.asyncio
    async def test_echo_message_no_user(self, mock_message):
        """Тест обработки сообщения без пользователя"""
        mock_message.from_user = None

        await echo_message(mock_message)

        mock_message.answer.assert_not_called()

    @pytest.mark.asyncio
    async def test_echo_message_user_not_registered(self, mock_message):
        """Тест обработки сообщения от незарегистрированного пользователя"""
        mock_session = AsyncMock()

        # Создаем асинхронный генератор
        async def async_session_generator():
            yield mock_session

        with patch('bot.handlers.echo.get_db_session', return_value=async_session_generator()):
            user_repo = Mock()
            user_repo.get_user_by_tg_id = AsyncMock(return_value=None)

            with patch('bot.handlers.echo.UserRepository', return_value=user_repo):
                await echo_message(mock_message)

        mock_message.answer.assert_called_once_with(
            "Пожалуйста, сначала зарегистрируйтесь, используя команду /start"
        )

    @pytest.mark.asyncio
    async def test_echo_message_successful_search(self, mock_message):
        """Тест успешного поиска по текстовому сообщению"""
        mock_session = AsyncMock()
        mock_user = Mock()
        mock_user.id = 1
        mock_user.hh_area_id = 1

        mock_search_query = Mock()
        mock_search_query.id = 1
        mock_search_query.results_count = 5

        mock_vacancies = [
            Mock(id=1, name="Python Developer"),
            Mock(id=2, name="Backend Developer")
        ]

        search_results = {
            "vacancies": [
                {"id": "1", "name": "Python Developer"},
                {"id": "2", "name": "Backend Developer"}
            ]
        }

        # Создаем асинхронный генератор
        async def async_session_generator():
            yield mock_session

        with patch('bot.handlers.echo.get_db_session', return_value=async_session_generator()):
            # Моки репозиториев
            user_repo = Mock()
            user_repo.get_user_by_tg_id = AsyncMock(return_value=mock_user)

            search_query_repo = Mock()
            search_query_repo.create_search_query = AsyncMock(return_value=mock_search_query)

            # Моки функций поиска
            with patch('bot.handlers.echo.UserRepository', return_value=user_repo), \
                 patch('bot.handlers.echo.SearchQueryRepository', return_value=search_query_repo), \
                 patch('bot.handlers.echo.execute_search', AsyncMock(return_value=search_results)), \
                 patch('bot.handlers.echo.cache_vacancies', AsyncMock(return_value=mock_vacancies)), \
                 patch('bot.handlers.echo.store_search_results', AsyncMock()), \
                 patch('bot.handlers.echo.get_vacancies_from_db', AsyncMock(return_value=mock_vacancies)), \
                 patch('bot.handlers.echo.format_search_page', AsyncMock(return_value="Форматированные результаты")), \
                 patch('bot.handlers.echo.create_pagination_keyboard', AsyncMock(return_value="Клавиатура")), \
                 patch('bot.handlers.echo.log_info') as mock_log:

                await echo_message(mock_message)

        # Проверяем, что сообщение с результатами было отправлено
        mock_message.answer.assert_called_once_with(
            "Форматированные результаты",
            reply_markup="Клавиатура"
        )

        # Проверяем логирование
        mock_log.assert_called_with(
            "Text search completed for user 123456",
            user_id=123456,
            query="Python разработчик"
        )

    @pytest.mark.asyncio
    async def test_echo_message_no_vacancies_found(self, mock_message):
        """Тест случая, когда не найдено вакансий"""
        mock_session = AsyncMock()
        mock_user = Mock()
        mock_user.id = 1
        mock_user.hh_area_id = 1

        mock_search_query = Mock()
        mock_search_query.id = 1

        search_results = {"vacancies": []}

        # Создаем асинхронный генератор
        async def async_session_generator():
            yield mock_session

        with patch('bot.handlers.echo.get_db_session', return_value=async_session_generator()):
            user_repo = Mock()
            user_repo.get_user_by_tg_id = AsyncMock(return_value=mock_user)

            search_query_repo = Mock()
            search_query_repo.create_search_query = AsyncMock(return_value=mock_search_query)

            with patch('bot.handlers.echo.UserRepository', return_value=user_repo), \
                 patch('bot.handlers.echo.SearchQueryRepository', return_value=search_query_repo), \
                 patch('bot.handlers.echo.execute_search', AsyncMock(return_value=search_results)):

                await echo_message(mock_message)

        mock_message.answer.assert_called_once_with(
            "К сожалению, не найдено вакансий по вашему запросу."
        )

    @pytest.mark.asyncio
    async def test_echo_message_search_error(self, mock_message):
        """Тест обработки ошибки при поиске"""
        mock_session = AsyncMock()
        mock_user = Mock()
        mock_user.id = 1
        mock_user.hh_area_id = 1

        mock_search_query = Mock()
        mock_search_query.id = 1

        # Создаем асинхронный генератор
        async def async_session_generator():
            yield mock_session

        with patch('bot.handlers.echo.get_db_session', return_value=async_session_generator()):
            user_repo = Mock()
            user_repo.get_user_by_tg_id = AsyncMock(return_value=mock_user)

            search_query_repo = Mock()
            search_query_repo.create_search_query = AsyncMock(return_value=mock_search_query)

            with patch('bot.handlers.echo.UserRepository', return_value=user_repo), \
                 patch('bot.handlers.echo.SearchQueryRepository', return_value=search_query_repo), \
                 patch('bot.handlers.echo.execute_search', AsyncMock(side_effect=Exception("API error"))), \
                 patch('bot.handlers.echo.log_info') as mock_log:

                await echo_message(mock_message)

        mock_message.answer.assert_called_once_with(
            "Произошла ошибка при поиске вакансий. Пожалуйста, попробуйте позже."
        )

        # Проверяем логирование ошибки
        mock_log.assert_called_with(
            "Text search error for user 123456: API error",
            user_id=123456,
            query="Python разработчик"
        )

    @pytest.mark.asyncio
    async def test_echo_message_database_operations(self, mock_message):
        """Тест корректности операций с базой данных"""
        mock_session = AsyncMock()
        mock_user = Mock()
        mock_user.id = 1
        mock_user.hh_area_id = 1

        mock_search_query = Mock()
        mock_search_query.id = 1
        mock_search_query.results_count = 3

        mock_vacancies = [Mock(id=1), Mock(id=2), Mock(id=3)]
        search_results = {"vacancies": [{"id": "1"}, {"id": "2"}, {"id": "3"}]}

        # Создаем асинхронный генератор
        async def async_session_generator():
            yield mock_session

        with patch('bot.handlers.echo.get_db_session', return_value=async_session_generator()):
            user_repo = Mock()
            user_repo.get_user_by_tg_id = AsyncMock(return_value=mock_user)

            search_query_repo = Mock()
            search_query_repo.create_search_query = AsyncMock(return_value=mock_search_query)

            with patch('bot.handlers.echo.UserRepository', return_value=user_repo), \
                 patch('bot.handlers.echo.SearchQueryRepository', return_value=search_query_repo), \
                 patch('bot.handlers.echo.execute_search', AsyncMock(return_value=search_results)), \
                 patch('bot.handlers.echo.cache_vacancies', AsyncMock(return_value=mock_vacancies)) as mock_cache_vacancies, \
                 patch('bot.handlers.echo.store_search_results', AsyncMock()) as mock_store_results, \
                 patch('bot.handlers.echo.get_vacancies_from_db', AsyncMock(return_value=mock_vacancies)) as mock_get_vacancies, \
                 patch('bot.handlers.echo.format_search_page', AsyncMock(return_value="Results")), \
                 patch('bot.handlers.echo.create_pagination_keyboard', AsyncMock(return_value="Keyboard")):

                await echo_message(mock_message)

        # Проверяем создание поискового запроса
        search_query_repo.create_search_query.assert_called_once_with(
            user_id=1,
            query_text="Python разработчик",
            search_params={
                "area_id": 1,
                "text": "Python разработчик"
            }
        )

        # Проверяем кэширование вакансий
        mock_cache_vacancies.assert_called_once_with(mock_session, search_results["vacancies"])

        # Проверяем сохранение результатов поиска
        mock_store_results.assert_called_once_with(
            mock_session, 1, 1, [1, 2, 3]
        )

        # Проверяем получение вакансий для пагинации
        mock_get_vacancies.assert_called_once_with(
            mock_session, 1, 1, offset=0, limit=5
        )

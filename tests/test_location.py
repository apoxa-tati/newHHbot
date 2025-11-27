from unittest.mock import AsyncMock, Mock, patch

import pytest
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.handlers.location import LocationStates, location_command, process_location


class TestLocationHandlers:
    """Тесты для обработчиков установки локации"""

    @pytest.fixture
    def mock_message(self):
        """Мок сообщения"""
        message = Mock(spec=Message)
        message.from_user = Mock()
        message.from_user.id = 123456
        message.text = "Москва"
        message.answer = AsyncMock()
        return message

    @pytest.fixture
    def mock_state(self):
        """Мок состояния FSM"""
        state = Mock(spec=FSMContext)
        state.set_state = AsyncMock()
        state.clear = AsyncMock()
        return state

    # Тесты для команды /location
    @pytest.mark.asyncio
    async def test_location_command_no_user(self, mock_state):
        """Тест команды /location без пользователя"""
        mock_message = Mock(spec=Message)
        mock_message.from_user = None
        mock_message.answer = AsyncMock()

        await location_command(mock_message, mock_state)

        # Проверяем, что ничего не вызвано
        mock_message.answer.assert_not_called()
        mock_state.set_state.assert_not_called()

    @pytest.mark.asyncio
    async def test_location_command_success(self, mock_message, mock_state):
        """Тест успешного выполнения команды /location"""
        with patch('bot.handlers.location.log_info') as mock_log:
            await location_command(mock_message, mock_state)

        # Проверяем установку состояния
        mock_state.set_state.assert_called_once_with(LocationStates.waiting_for_city)

        # Проверяем отправку сообщения с запросом города
        mock_message.answer.assert_called_once_with(
            "Пожалуйста, введите название вашего города для поиска вакансий:"
        )

        # Проверяем логирование
        mock_log.assert_called_once_with(
            f"User {mock_message.from_user.id} initiated location setup",
            user_id=mock_message.from_user.id
        )

    # Тесты для обработки введенного города
    @pytest.mark.asyncio
    async def test_process_location_no_user(self, mock_state):
        """Тест обработки локации без пользователя"""
        mock_message = Mock(spec=Message)
        mock_message.from_user = None
        mock_message.text = "Москва"
        mock_message.answer = AsyncMock()

        await process_location(mock_message, mock_state)

        # Проверяем, что ничего не вызвано
        mock_message.answer.assert_not_called()
        mock_state.clear.assert_not_called()

    @pytest.mark.asyncio
    async def test_process_location_city_not_found(self, mock_message, mock_state):
        """Тест обработки когда город не найден в HH API"""
        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.location.get_db_session', return_value=async_session_generator()), \
             patch('bot.handlers.location.hh_service.find_area_by_name', AsyncMock(return_value=None)), \
             patch('bot.handlers.location.log_info') as mock_log:

            await process_location(mock_message, mock_state)

        # Проверяем сообщение об ошибке
        mock_message.answer.assert_called_once_with(
            f"Город '{mock_message.text}' не найден. Пожалуйста, уточните название и попробуйте снова."
        )

        # Проверяем, что состояние НЕ очищено (пользователь может ввести другой город)
        mock_state.clear.assert_not_called()

    @pytest.mark.asyncio
    async def test_process_location_success(self, mock_message, mock_state):
        """Тест успешной установки локации"""
        mock_area = {
            "id": "1",
            "name": "Москва"
        }

        mock_user = Mock()  # Мок пользователя

        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            mock_session = AsyncMock()
            yield mock_session

        with patch('bot.handlers.location.get_db_session', return_value=async_session_generator()), \
             patch('bot.handlers.location.hh_service.find_area_by_name', AsyncMock(return_value=mock_area)), \
             patch('bot.handlers.location.UserRepository') as mock_user_repo_class, \
             patch('bot.handlers.location.log_info') as mock_log:

            # Настраиваем мок репозитория
            mock_user_repo = AsyncMock()
            mock_user_repo.update_user_location = AsyncMock(return_value=mock_user)
            mock_user_repo_class.return_value = mock_user_repo

            await process_location(mock_message, mock_state)

        # Проверяем обновление локации пользователя
        mock_user_repo.update_user_location.assert_called_once_with(
            tg_user_id=mock_message.from_user.id,
            city="Москва",
            hh_area_id=1  # Проверяем конвертацию строки в int
        )

        # Проверяем сообщение об успехе
        mock_message.answer.assert_called_once_with(
            f"Ваш город установлен на: {mock_area['name']} (ID: {mock_area['id']})"
        )

        # Проверяем логирование успеха
        mock_log.assert_called_with(
            f"User {mock_message.from_user.id} location set to {mock_area['name']}",
            user_id=mock_message.from_user.id,
            city=mock_area["name"]
        )

        # Проверяем очистку состояния
        mock_state.clear.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_location_user_not_found_in_db(self, mock_message, mock_state):
        """Тест обработки когда пользователь не найден в БД"""
        mock_area = {
            "id": "1",
            "name": "Москва"
        }

        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            mock_session = AsyncMock()
            yield mock_session

        with patch('bot.handlers.location.get_db_session', return_value=async_session_generator()), \
             patch('bot.handlers.location.hh_service.find_area_by_name', AsyncMock(return_value=mock_area)), \
             patch('bot.handlers.location.UserRepository') as mock_user_repo_class, \
             patch('bot.handlers.location.log_info'):

            # Настраиваем мок репозитория (возвращает None - пользователь не найден)
            mock_user_repo = AsyncMock()
            mock_user_repo.update_user_location = AsyncMock(return_value=None)
            mock_user_repo_class.return_value = mock_user_repo

            await process_location(mock_message, mock_state)

        # Проверяем сообщение об ошибке сохранения
        mock_message.answer.assert_called_once_with(
            "Произошла ошибка при сохранении вашего города. Попробуйте снова."
        )

        # Проверяем очистку состояния
        mock_state.clear.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_location_exception_during_processing(self, mock_message, mock_state):
        """Тест обработки исключения при установке локации"""
        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.location.get_db_session', return_value=async_session_generator()), \
             patch('bot.handlers.location.hh_service.find_area_by_name',
                   AsyncMock(side_effect=Exception("API error"))), \
             patch('bot.handlers.location.log_info') as mock_log:

            await process_location(mock_message, mock_state)

        # Проверяем сообщение об общей ошибке
        mock_message.answer.assert_called_once_with(
            "Произошла ошибка при обработке вашего запроса. Пожалуйста, попробуйте снова."
        )

        # Проверяем логирование ошибки
        mock_log.assert_called_with(
            f"Location error for user {mock_message.from_user.id}: API error",
            user_id=mock_message.from_user.id,
            city=mock_message.text
        )

        # Проверяем очистку состояния
        mock_state.clear.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_location_area_id_conversion_to_int(self, mock_message, mock_state):
        """Тест конвертации area_id из строки в int"""
        mock_area = {
            "id": "123",  # ID как строка
            "name": "Санкт-Петербург"
        }

        mock_user = Mock()

        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            mock_session = AsyncMock()
            yield mock_session

        with patch('bot.handlers.location.get_db_session', return_value=async_session_generator()), \
             patch('bot.handlers.location.hh_service.find_area_by_name', AsyncMock(return_value=mock_area)), \
             patch('bot.handlers.location.UserRepository') as mock_user_repo_class, \
             patch('bot.handlers.location.log_info'):

            mock_user_repo = AsyncMock()
            mock_user_repo.update_user_location = AsyncMock(return_value=mock_user)
            mock_user_repo_class.return_value = mock_user_repo

            await process_location(mock_message, mock_state)

        # Проверяем, что area_id конвертирован в int
        mock_user_repo.update_user_location.assert_called_once_with(
            tg_user_id=mock_message.from_user.id,
            city="Санкт-Петербург",
            hh_area_id=123  # Должно быть int, а не str
        )

    @pytest.mark.asyncio
    async def test_process_location_empty_city_name(self, mock_message, mock_state):
        """Тест обработки пустого названия города"""
        mock_message.text = "  "  # Пустая строка

        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.location.get_db_session', return_value=async_session_generator()), \
             patch('bot.handlers.location.hh_service.find_area_by_name', AsyncMock(return_value=None)):

            await process_location(mock_message, mock_state)

        # Проверяем сообщение об ошибке
        mock_message.answer.assert_called_once_with(
            "Город '  ' не найден. Пожалуйста, уточните название и попробуйте снова."
        )

        # Проверяем, что состояние НЕ очищено
        mock_state.clear.assert_not_called()

    @pytest.mark.asyncio
    async def test_process_location_special_characters_city_name(self, mock_message, mock_state):
        """Тест обработки города со специальными символами"""
        mock_message.text = "Санкт-Петербург"
        mock_area = {
            "id": "2",
            "name": "Санкт-Петербург"
        }

        mock_user = Mock()

        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            mock_session = AsyncMock()
            yield mock_session

        with patch('bot.handlers.location.get_db_session', return_value=async_session_generator()), \
             patch('bot.handlers.location.hh_service.find_area_by_name', AsyncMock(return_value=mock_area)), \
             patch('bot.handlers.location.UserRepository') as mock_user_repo_class, \
             patch('bot.handlers.location.log_info'):

            mock_user_repo = AsyncMock()
            mock_user_repo.update_user_location = AsyncMock(return_value=mock_user)
            mock_user_repo_class.return_value = mock_user_repo

            await process_location(mock_message, mock_state)

        # Проверяем успешную обработку
        mock_user_repo.update_user_location.assert_called_once_with(
            tg_user_id=mock_message.from_user.id,
            city="Санкт-Петербург",
            hh_area_id=2
        )

        mock_message.answer.assert_called_once_with(
            "Ваш город установлен на: Санкт-Петербург (ID: 2)"
        )

        mock_state.clear.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_location_case_insensitive_search(self, mock_message, mock_state):
        """Тест нечувствительности к регистру при поиске города"""
        mock_message.text = "москва"  # нижний регистр
        mock_area = {
            "id": "1",
            "name": "Москва"  # HH API возвращает в правильном регистре
        }

        mock_user = Mock()

        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            mock_session = AsyncMock()
            yield mock_session

        with patch('bot.handlers.location.get_db_session', return_value=async_session_generator()), \
             patch('bot.handlers.location.hh_service.find_area_by_name', AsyncMock(return_value=mock_area)), \
             patch('bot.handlers.location.UserRepository') as mock_user_repo_class, \
             patch('bot.handlers.location.log_info'):

            mock_user_repo = AsyncMock()
            mock_user_repo.update_user_location = AsyncMock(return_value=mock_user)
            mock_user_repo_class.return_value = mock_user_repo

            await process_location(mock_message, mock_state)

        # Проверяем, что сохраняется название от HH API, а не от пользователя
        mock_user_repo.update_user_location.assert_called_once_with(
            tg_user_id=mock_message.from_user.id,
            city="Москва",  # Из HH API, а не "москва"
            hh_area_id=1
        )

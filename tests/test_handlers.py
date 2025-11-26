import pytest
from unittest.mock import AsyncMock, Mock, patch, MagicMock
from aiogram.types import Message, User as TelegramUser
from bot.handlers.start import start_command


@pytest.mark.asyncio
async def test_start_command():
    """
    Тестирование команды /start
    """
    # Создаем мок сообщения
    mock_user = Mock(spec=TelegramUser)
    mock_user.id = 123456789
    mock_user.username = "test_user"
    mock_user.first_name = "Test"
    mock_user.last_name = "User"
    mock_user.language_code = "ru"

    mock_message = Mock(spec=Message)
    mock_message.from_user = mock_user
    mock_message.answer = AsyncMock()

    # Мокаем сессию базы данных
    with patch('bot.handlers.start.get_db_session') as mock_get_session:
        mock_session = AsyncMock()
        mock_get_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_get_session.__aexit__ = AsyncMock()

        # Мокаем репозиторий
        with patch('bot.handlers.start.UserRepository') as mock_user_repo_class:
            mock_user_repo = Mock()  # Используем Mock вместо AsyncMock
            mock_user_repo.get_or_create_user = AsyncMock()
            # Возвращаем мок-пользователя
            mock_created_user = Mock()
            mock_user_repo.get_or_create_user.return_value = mock_created_user
            mock_user_repo_class.return_value = mock_user_repo

            # Вызываем команду
            await start_command(mock_message)

            # Проверяем, что сообщение было отправлено
            mock_message.answer.assert_called_once()
            # Проверяем, что пользователь был создан или получен
            mock_user_repo.get_or_create_user.assert_called_once_with(
                tg_user_id=123456789,
                username="test_user",
                first_name="Test",
                last_name="User",
                language_code="ru"
            )


@pytest.mark.asyncio
async def test_start_command_no_user():
    """
    Тестирование команды /start когда from_user None
    """
    # Создаем мок сообщения без пользователя
    mock_message = Mock(spec=Message)
    mock_message.from_user = None

    # Вызываем команду
    await start_command(mock_message)

    # Проверяем, что сообщение не было отправлено
    mock_message.answer.assert_not_called()


@pytest.mark.asyncio
async def test_search_command():
    """
    Тестирование команды /search
    """
    from aiogram.fsm.context import FSMContext
    from aiogram.types import Message
    from bot.handlers.search import search_command
    from bot.handlers.search import SearchStates

    # Создаем мок сообщения
    mock_user = Mock(spec=TelegramUser)
    mock_user.id = 123456789

    mock_message = Mock(spec=Message)
    mock_message.from_user = mock_user
    mock_message.answer = AsyncMock()

    # Создаем мок состояния
    mock_state = AsyncMock(spec=FSMContext)
    mock_state.set_state = AsyncMock()

    # Вызываем команду
    await search_command(mock_message, mock_state)

    # Проверяем, что состояние было установлено
    mock_state.set_state.assert_called_once_with(SearchStates.waiting_for_query)

    # Проверяем, что отправлено сообщение с просьбой ввести запрос
    mock_message.answer.assert_called_once()
    assert "Введите поисковый запрос" in mock_message.answer.call_args[0][0]


@pytest.mark.asyncio
async def test_help_command():
    """
    Тестирование команды /help
    """
    from aiogram.types import Message
    from bot.handlers.help import help_command

    # Создаем мок сообщения
    mock_message = Mock(spec=Message)
    mock_message.answer = AsyncMock()

    # Вызываем команду
    await help_command(mock_message)

    # Проверяем, что сообщение было отправлено
    mock_message.answer.assert_called_once()
    assert "HH Bot - Помощь" in mock_message.answer.call_args[0][0]
    assert "Доступные команды:" in mock_message.answer.call_args[0][0]
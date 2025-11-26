import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import select
from bot.db.user_repository import UserRepository
from bot.db.models import User


@pytest.mark.asyncio
async def test_user_repository_get_or_create():
    """
    Тестирование репозитория пользователя - получение/создание
    """
    # Создаем мок сессии
    mock_session = AsyncMock(spec=AsyncSession)

    # Настройка возвращаемого значения для execute
    mock_execute_result = AsyncMock()
    mock_execute_result.scalar_one_or_none.return_value = None  # Нет существующего пользователя
    mock_session.execute.return_value = mock_execute_result

    # Создаем репозиторий
    user_repo = UserRepository(mock_session)

    # Вызываем метод
    user = await user_repo.get_or_create_user(
        tg_user_id=123456789,
        username="test_user",
        first_name="Test",
        last_name="User"
    )

    # Проверяем, что метод execute был вызван с правильным запросом
    assert mock_session.execute.called
    # Проверяем, что методы были вызваны
    assert mock_session.add.called
    assert mock_session.commit.called


@pytest.mark.asyncio
async def test_user_repository_get_user_by_tg_id():
    """
    Тестирование получения пользователя по Telegram ID
    """
    # Создаем мок сессии
    mock_session = AsyncMock(spec=AsyncSession)

    # Создаем мок пользователя
    mock_user = MagicMock()
    mock_user.id = 1
    mock_user.tg_user_id = 123456789
    mock_user.username = "test_user"

    # Настройка возвращаемого значения для execute
    mock_execute_result = AsyncMock()
    mock_execute_result.scalar_one_or_none.return_value = mock_user
    mock_session.execute.return_value = mock_execute_result

    # Создаем репозиторий
    user_repo = UserRepository(mock_session)

    # Вызываем метод
    user = await user_repo.get_user_by_tg_id(123456789)

    # Проверяем результат
    assert user is not None
    assert user.tg_user_id == 123456789
    assert user.username == "test_user"


@pytest.mark.asyncio
async def test_user_repository_update_location():
    """
    Тестирование обновления местоположения пользователя
    """
    # Создаем мок сессии
    mock_session = AsyncMock(spec=AsyncSession)

    # Создаем мок пользователя
    mock_user = MagicMock()
    mock_user.id = 1
    mock_user.tg_user_id = 123456789
    mock_user.city = "Москва"
    mock_user.hh_area_id = 1

    # Настройка возвращаемого значения для execute
    mock_execute_result = AsyncMock()
    mock_execute_result.scalar_one_or_none.return_value = mock_user
    mock_session.execute.return_value = mock_execute_result

    # Создаем репозиторий
    user_repo = UserRepository(mock_session)

    # Вызываем метод
    updated_user = await user_repo.update_user_location(123456789, "Санкт-Петербург", 2)

    # Проверяем, что атрибуты пользователя были установлены
    assert mock_user.city == "Санкт-Петербург"
    assert mock_user.hh_area_id == 2
    assert mock_session.commit.called
from unittest.mock import AsyncMock, Mock, patch

import pytest
from aiogram import Bot

from bot.handlers.daily_subscription import (
    daily_vacancy_subscription,
    format_vacancy_for_subscription,
)


class TestDailyVacancySubscription:
    """Тесты для ежедневной рассылки вакансий"""

    @pytest.fixture
    def mock_bot(self):
        """Мок бота Telegram"""
        bot = Mock(spec=Bot)
        bot.send_message = AsyncMock()
        return bot

    @pytest.fixture
    def mock_user(self):
        """Мок пользователя с настройками"""
        user = Mock()
        user.tg_user_id = 123456
        user.search_settings = {
            'position': 'Python разработчик',
            'min_salary': 100000,
            'experience': 'between1And3'
        }
        user.desired_position = 'Python разработчик'
        user.hh_area_id = 1
        return user

    @pytest.fixture
    def sample_vacancy(self):
        """Пример вакансии"""
        return {
            'name': 'Python Developer',
            'employer': {'name': 'Tech Company'},
            'area': {'name': 'Москва'},
            'salary': {
                'from': 100000,
                'to': 150000,
                'currency': 'RUR'
            },
            'alternate_url': 'https://hh.ru/vacancy/123'
        }

    def test_format_vacancy_for_subscription(self, sample_vacancy):
        """Тест форматирования вакансии для рассылки"""
        result = format_vacancy_for_subscription(sample_vacancy)

        assert 'Python Developer' in result
        assert 'Tech Company' in result
        assert 'Москва' in result
        assert '100000 руб.' in result
        assert 'до 150000 руб.' in result
        assert 'https://hh.ru/vacancy/123' in result

    def test_format_vacancy_without_salary(self):
        """Тест форматирования вакансии без зарплаты"""
        vacancy = {
            'name': 'Python Developer',
            'employer': {'name': 'Tech Company'},
            'area': {'name': 'Москва'},
            'alternate_url': 'https://hh.ru/vacancy/123'
        }

        result = format_vacancy_for_subscription(vacancy)
        assert 'Зарплата: Не указано' in result

    @pytest.mark.asyncio
    async def test_daily_subscription_no_users(self, mock_bot):
        """Тест рассылки когда нет пользователей"""
        with patch('bot.handlers.daily_subscription.get_db_session') as mock_session:
            # Мокаем пустой список пользователей
            mock_session.return_value.__aenter__.return_value = None
            mock_user_repo = Mock()
            mock_user_repo.get_users_for_daily_subscription.return_value = []

            with patch('bot.handlers.daily_subscription.UserRepository', return_value=mock_user_repo):
                await daily_vacancy_subscription(mock_bot)

        # Проверяем, что сообщения не отправлялись
        mock_bot.send_message.assert_not_called()

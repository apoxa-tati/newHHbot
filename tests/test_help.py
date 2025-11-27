from unittest.mock import AsyncMock

import pytest
from aiogram.types import Message

from bot.handlers.help import help_command


class TestHelpCommand:
    """Тесты для обработки команды /help"""

    @pytest.fixture
    def mock_message(self):
        """Мок сообщения"""
        message = AsyncMock(spec=Message)
        message.answer = AsyncMock()
        return message

    @pytest.mark.asyncio
    async def test_help_command_success(self, mock_message):
        """Тест успешного выполнения команды /help"""
        await help_command(mock_message)

        # Проверяем, что сообщение было отправлено
        mock_message.answer.assert_called_once()

        # Получаем переданный текст
        called_args = mock_message.answer.call_args
        help_text = called_args[0][0]  # Первый позиционный аргумент

        # Проверяем основные элементы help текста
        assert "🤖 <b>HH Bot - Помощь</b>" in help_text
        assert "<b>Доступные команды:</b>" in help_text
        assert "/start - начать работу с ботом" in help_text
        assert "/search - начать поиск вакансий" in help_text
        assert "/location - указать город для поиска" in help_text
        assert "/profile - посмотреть и настроить профиль" in help_text
        assert "/help - показать это сообщение" in help_text
        assert "<b>Как пользоваться ботом:</b>" in help_text
        assert "<b>Функции бота:</b>" in help_text

    @pytest.mark.asyncio
    async def test_help_command_contains_features(self, mock_message):
        """Тест, что help текст содержит все функции бота"""
        await help_command(mock_message)

        called_args = mock_message.answer.call_args
        help_text = called_args[0][0]

        # Проверяем описание функций
        assert "🔍 Поиск вакансий на hh.ru" in help_text
        assert "📍 Фильтрация по локации" in help_text
        assert "📅 Пагинация результатов" in help_text
        assert "💬 Анализ вакансий с помощью ИИ" in help_text
        assert "📋 Генерация сопроводительных писем и резюме" in help_text

    @pytest.mark.asyncio
    async def test_help_command_usage_instructions(self, mock_message):
        """Тест инструкций по использованию"""
        await help_command(mock_message)

        called_args = mock_message.answer.call_args
        help_text = called_args[0][0]

        # Проверяем инструкции
        assert "1. Используйте /location чтобы указать ваш город" in help_text
        assert "2. Используйте /search чтобы начать поиск вакансий" in help_text
        assert "3. Можно просто отправить текстовое сообщение с поисковым запросом" in help_text

    @pytest.mark.asyncio
    async def test_help_command_html_formatting(self, mock_message):
        """Тест HTML форматирования"""
        await help_command(mock_message)

        called_args = mock_message.answer.call_args
        help_text = called_args[0][0]

        # Проверяем наличие HTML тегов
        assert "<b>" in help_text
        assert "</b>" in help_text

    @pytest.mark.asyncio
    async def test_help_command_no_extra_calls(self, mock_message):
        """Тест, что команда не делает лишних вызовов"""
        await help_command(mock_message)

        # Проверяем, что answer был вызван ровно один раз
        assert mock_message.answer.call_count == 1

    @pytest.mark.asyncio
    async def test_help_command_complete_structure(self, mock_message):
        """Тест полной структуры help сообщения"""
        await help_command(mock_message)

        called_args = mock_message.answer.call_args
        help_text = called_args[0][0]

        # Проверяем основные разделы
        sections = [
            "🤖 <b>HH Bot - Помощь</b>",
            "<b>Доступные команды:</b>",
            "<b>Как пользоваться ботом:</b>",
            "<b>Функции бота:</b>",
            "Если у вас есть вопросы, просто напишите нам!"
        ]

        for section in sections:
            assert section in help_text, f"Раздел '{section}' отсутствует в help тексте"

    @pytest.mark.asyncio
    async def test_help_command_all_commands_listed(self, mock_message):
        """Тест, что перечислены все команды"""
        await help_command(mock_message)

        called_args = mock_message.answer.call_args
        help_text = called_args[0][0]

        commands = [
            "/start",
            "/search",
            "/location",
            "/profile",
            "/help"
        ]

        for command in commands:
            assert command in help_text, f"Команда '{command}' отсутствует в help тексте"

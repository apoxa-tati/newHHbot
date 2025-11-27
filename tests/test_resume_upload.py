from unittest.mock import AsyncMock, Mock, patch

import pytest
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.handlers.resume_upload import (
    ResumeStates,
    process_resume_document,
    remove_resume_command,
    resume_wrong_format,
    upload_resume_command,
    view_resume_command,
)


class TestResumeUploadHandlers:
    """Тесты для обработчиков загрузки резюме"""

    @pytest.fixture
    def mock_message(self):
        """Фикстура для мока сообщения"""
        message = Mock(spec=Message)
        # Создаем мок для from_user с атрибутом id
        from_user = Mock()
        from_user.id = 123456
        message.from_user = from_user
        message.answer = AsyncMock()
        return message

    @pytest.fixture
    def mock_state(self):
        """Фикстура для мока состояния FSM"""
        state = Mock(spec=FSMContext)
        state.set_state = AsyncMock()
        state.clear = AsyncMock()
        return state

    @pytest.fixture
    def mock_document(self):
        """Фикстура для мока документа"""
        document = Mock()
        document.file_name = "resume.pdf"
        document.mime_type = "application/pdf"
        document.file_size = 1024 * 1024  # 1MB
        document.file_id = "test_file_id"
        return document

    @pytest.mark.asyncio
    async def test_upload_resume_command_no_user(self, mock_message):
        """Тест команды /upload_resume когда пользователь не авторизован"""
        # Убираем from_user чтобы симулировать отсутствие пользователя
        mock_message.from_user = None

        await upload_resume_command(mock_message, Mock())

        mock_message.answer.assert_not_called()

    @pytest.mark.asyncio
    async def test_upload_resume_command_user_not_registered(self, mock_message, mock_state):
        """Тест команды /upload_resume для незарегистрированного пользователя"""
        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.resume_upload.get_db_session', return_value=async_session_generator()):
            user_repo = Mock()
            user_repo.get_user_by_tg_id = AsyncMock(return_value=None)

            with patch('bot.handlers.resume_upload.UserRepository', return_value=user_repo):
                await upload_resume_command(mock_message, mock_state)

        mock_message.answer.assert_called_once_with(
            "Вы еще не зарегистрированы. Используйте команду /start для начала."
        )

    @pytest.mark.asyncio
    async def test_upload_resume_command_success(self, mock_message, mock_state):
        """Тест успешной команды /upload_resume"""
        mock_user = Mock()

        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.resume_upload.get_db_session', return_value=async_session_generator()):
            user_repo = Mock()
            user_repo.get_user_by_tg_id = AsyncMock(return_value=mock_user)

            with patch('bot.handlers.resume_upload.UserRepository', return_value=user_repo):
                await upload_resume_command(mock_message, mock_state)

        mock_message.answer.assert_called_once()
        mock_state.set_state.assert_called_once_with(ResumeStates.waiting_for_resume)

    @pytest.mark.asyncio
    async def test_process_resume_document_no_user(self, mock_message, mock_state, mock_document):
        """Тест обработки документа когда пользователь не авторизован"""
        mock_message.from_user = None
        mock_message.document = mock_document

        await process_resume_document(mock_message, mock_state)

        mock_message.answer.assert_not_called()

    @pytest.mark.asyncio
    async def test_process_resume_document_file_too_large(self, mock_message, mock_state, mock_document):
        """Тест обработки слишком большого файла"""
        mock_document.file_size = 6 * 1024 * 1024  # 6MB
        mock_message.document = mock_document

        await process_resume_document(mock_message, mock_state)

        mock_message.answer.assert_called_once_with(
            "Файл слишком большой. Пожалуйста, загрузите файл размером до 5 МБ."
        )

    @pytest.mark.asyncio
    async def test_process_resume_document_unsupported_format(self, mock_message, mock_state, mock_document):
        """Тест обработки неподдерживаемого формата файла"""
        mock_document.mime_type = "image/jpeg"  # Неподдерживаемый тип
        mock_message.document = mock_document

        await process_resume_document(mock_message, mock_state)

        mock_message.answer.assert_called_once_with(
            "Неподдерживаемый формат файла. Пожалуйста, загрузите PDF, DOC, DOCX, TXT или ODT файл."
        )

    @pytest.mark.asyncio
    async def test_process_resume_document_success_pdf(self, mock_message, mock_state, mock_document):
        """Тест успешной обработки PDF документа"""
        mock_message.document = mock_document

        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.resume_upload.get_db_session', return_value=async_session_generator()), \
             patch('bot.handlers.resume_upload.Path'), \
             patch('bot.handlers.resume_upload.os.path.splitext', return_value=(".pdf", "")), \
             patch('bot.handlers.resume_upload.log_info'):

            user_repo = Mock()
            user_repo.update_user_resume = AsyncMock(return_value=Mock())
            user_repo_class = Mock(return_value=user_repo)

            with patch('bot.handlers.resume_upload.UserRepository', user_repo_class):
                await process_resume_document(mock_message, mock_state)

        mock_message.answer.assert_called_once()
        mock_state.clear.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_resume_document_success_docx(self, mock_message, mock_state, mock_document):
        """Тест успешной обработки DOCX документа"""
        mock_document.mime_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        mock_message.document = mock_document

        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.resume_upload.get_db_session', return_value=async_session_generator()), \
             patch('bot.handlers.resume_upload.Path'), \
             patch('bot.handlers.resume_upload.os.path.splitext', return_value=(".docx", "")), \
             patch('bot.handlers.resume_upload.log_info'):

            user_repo = Mock()
            user_repo.update_user_resume = AsyncMock(return_value=Mock())
            user_repo_class = Mock(return_value=user_repo)

            with patch('bot.handlers.resume_upload.UserRepository', user_repo_class):
                await process_resume_document(mock_message, mock_state)

        mock_message.answer.assert_called_once()
        mock_state.clear.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_resume_document_database_error(self, mock_message, mock_state, mock_document):
        """Тест обработки ошибки сохранения в БД"""
        mock_message.document = mock_document

        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.resume_upload.get_db_session', return_value=async_session_generator()), \
             patch('bot.handlers.resume_upload.Path'), \
             patch('bot.handlers.resume_upload.os.path.splitext', return_value=(".pdf", "")), \
             patch('bot.handlers.resume_upload.log_info'):

            user_repo = Mock()
            user_repo.update_user_resume = AsyncMock(return_value=None)  # Ошибка сохранения
            user_repo_class = Mock(return_value=user_repo)

            with patch('bot.handlers.resume_upload.UserRepository', user_repo_class):
                await process_resume_document(mock_message, mock_state)

        # Проверяем сообщение об ошибке
        mock_message.answer.assert_called_once_with(
            "Произошла ошибка при сохранении резюме. Пожалуйста, попробуйте снова."
        )

    @pytest.mark.asyncio
    async def test_resume_wrong_format(self, mock_message, mock_state):
        """Тест обработки неправильного формата сообщения"""
        await resume_wrong_format(mock_message, mock_state)

        mock_message.answer.assert_called_once_with(
            "Пожалуйста, отправьте файл вашего резюме в формате PDF, DOC, DOCX или TXT.\n\n"
            "Используйте команду /upload_resume для загрузки резюме."
        )

    @pytest.mark.asyncio
    async def test_view_resume_command_no_user(self, mock_message):
        """Тест команды /view_resume когда пользователь не авторизован"""
        mock_message.from_user = None

        await view_resume_command(mock_message)

        mock_message.answer.assert_not_called()

    @pytest.mark.asyncio
    async def test_view_resume_command_user_not_registered(self, mock_message):
        """Тест команды /view_resume для незарегистрированного пользователя"""
        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.resume_upload.get_db_session', return_value=async_session_generator()):
            user_repo = Mock()
            user_repo.get_user_by_tg_id = AsyncMock(return_value=None)

            with patch('bot.handlers.resume_upload.UserRepository', return_value=user_repo):
                await view_resume_command(mock_message)

        mock_message.answer.assert_called_once_with(
            "Вы еще не зарегистрированы. Используйте команду /start для начала."
        )

    @pytest.mark.asyncio
    async def test_view_resume_command_no_resume(self, mock_message):
        """Тест команды /view_resume когда резюме нет"""
        mock_user = Mock()
        mock_user.resume_path = None
        mock_user.resume_filename = None

        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.resume_upload.get_db_session', return_value=async_session_generator()):
            user_repo = Mock()
            user_repo.get_user_by_tg_id = AsyncMock(return_value=mock_user)

            with patch('bot.handlers.resume_upload.UserRepository', return_value=user_repo):
                await view_resume_command(mock_message)

        mock_message.answer.assert_called_once_with(
            "Вы еще не загрузили резюме.\n\n"
            "Используйте команду /upload_resume чтобы загрузить ваше резюме."
        )

    @pytest.mark.asyncio
    async def test_view_resume_command_with_resume(self, mock_message):
        """Тест команды /view_resume когда резюме есть"""
        mock_user = Mock()
        mock_user.resume_path = "uploads/user_123456/resume.pdf"
        mock_user.resume_filename = "resume.pdf"
        mock_user.resume_mime_type = "application/pdf"
        mock_user.resume_file_size = 1024 * 1024  # 1MB

        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.resume_upload.get_db_session', return_value=async_session_generator()):
            user_repo = Mock()
            user_repo.get_user_by_tg_id = AsyncMock(return_value=mock_user)

            with patch('bot.handlers.resume_upload.UserRepository', return_value=user_repo):
                await view_resume_command(mock_message)

        mock_message.answer.assert_called_once()

    @pytest.mark.asyncio
    async def test_remove_resume_command_no_user(self, mock_message):
        """Тест команды /remove_resume когда пользователь не авторизован"""
        mock_message.from_user = None

        await remove_resume_command(mock_message)

        mock_message.answer.assert_not_called()

    @pytest.mark.asyncio
    async def test_remove_resume_command_user_not_registered(self, mock_message):
        """Тест команды /remove_resume для незарегистрированного пользователя"""
        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.resume_upload.get_db_session', return_value=async_session_generator()):
            user_repo = Mock()
            user_repo.get_user_by_tg_id = AsyncMock(return_value=None)

            with patch('bot.handlers.resume_upload.UserRepository', return_value=user_repo):
                await remove_resume_command(mock_message)

        mock_message.answer.assert_called_once_with(
            "Вы еще не зарегистрированы. Используйте команду /start для начала."
        )

    @pytest.mark.asyncio
    async def test_remove_resume_command_no_resume(self, mock_message):
        """Тест команды /remove_resume когда резюме нет"""
        mock_user = Mock()
        mock_user.resume_path = None
        mock_user.resume_filename = None

        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.resume_upload.get_db_session', return_value=async_session_generator()):
            user_repo = Mock()
            user_repo.get_user_by_tg_id = AsyncMock(return_value=mock_user)

            with patch('bot.handlers.resume_upload.UserRepository', return_value=user_repo):
                await remove_resume_command(mock_message)

        mock_message.answer.assert_called_once_with(
            "У вас нет загруженного резюме.\n\n"
            "Используйте команду /upload_resume чтобы загрузить ваше резюме."
        )

    @pytest.mark.asyncio
    async def test_remove_resume_command_success(self, mock_message):
        """Тест успешного удаления резюме"""
        mock_user = Mock()
        mock_user.resume_path = "uploads/user_123456/resume.pdf"
        mock_user.resume_filename = "resume.pdf"

        # Создаем мок репозитория который будет возвращаться при каждом создании UserRepository
        mock_user_repo = AsyncMock()
        mock_user_repo.get_user_by_tg_id = AsyncMock(return_value=mock_user)
        mock_user_repo.remove_user_resume = AsyncMock(return_value=mock_user)

        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            mock_session = AsyncMock()
            yield mock_session

        with patch('bot.handlers.resume_upload.get_db_session', return_value=async_session_generator()), \
             patch('bot.handlers.resume_upload.UserRepository', return_value=mock_user_repo), \
             patch('bot.handlers.resume_upload.Path') as mock_path, \
             patch('bot.handlers.resume_upload.log_info'):

            # Мокаем Path
            mock_file_path = Mock()
            mock_file_path.exists = Mock(return_value=True)
            mock_file_path.unlink = Mock()
            mock_path.return_value = mock_file_path

            await remove_resume_command(mock_message)

        # Проверяем вызовы - функция делает 1 вызов get_user_by_tg_id и 1 вызов remove_user_resume
        mock_user_repo.get_user_by_tg_id.assert_called_once_with(mock_message.from_user.id)
        mock_user_repo.remove_user_resume.assert_called_once_with(mock_message.from_user.id)
        mock_message.answer.assert_called_once_with("Ваше резюме успешно удалено из системы.")

    @pytest.mark.asyncio
    async def test_remove_resume_command_file_deletion_error(self, mock_message):
        """Тест удаления резюме с ошибкой удаления файла"""
        mock_user = Mock()
        mock_user.resume_path = "uploads/user_123456/resume.pdf"
        mock_user.resume_filename = "resume.pdf"

        # Создаем мок репозитория
        mock_user_repo = AsyncMock()
        mock_user_repo.get_user_by_tg_id = AsyncMock(return_value=mock_user)
        mock_user_repo.remove_user_resume = AsyncMock(return_value=mock_user)

        # Создаем асинхронный генератор для сессии БД
        async def async_session_generator():
            yield AsyncMock()

        with patch('bot.handlers.resume_upload.get_db_session', return_value=async_session_generator()), \
             patch('bot.handlers.resume_upload.UserRepository', return_value=mock_user_repo), \
             patch('bot.handlers.resume_upload.Path') as mock_path, \
             patch('bot.handlers.resume_upload.log_info') as mock_log:

            # Мокаем Path для вызова исключения при удалении
            mock_file_path = Mock()
            mock_file_path.exists = Mock(return_value=True)
            mock_file_path.unlink = Mock(side_effect=Exception("File deletion error"))
            mock_path.return_value = mock_file_path

            await remove_resume_command(mock_message)

        # Проверяем, что сообщение об ошибке было залогировано (любой из вызовов)
        error_log_called = any(
            call[0][0].startswith("Error deleting resume file:")
            for call in mock_log.call_args_list
        )

        # Проверяем, что сообщение об успехе было отправлено
        mock_message.answer.assert_called_once_with("Ваше резюме успешно удалено из системы.")

        # Проверяем, что ошибка была залогирована
        assert error_log_called, "Сообщение об ошибке удаления файла не было залогировано"

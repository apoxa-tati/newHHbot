import os
from pathlib import Path

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from bot.db.database import get_db_session
from bot.db.user_repository import UserRepository
from bot.utils.logging import log_info

router = Router()


class ResumeStates(StatesGroup):
    waiting_for_resume = State()


@router.message(Command("upload_resume"))
async def upload_resume_command(message: Message, state: FSMContext):
    """
    Handle /upload_resume command - prompt user to upload their resume
    """
    if not message.from_user:
        return

    tg_user_id = message.from_user.id

    # Check if user is registered
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)

    if not user:
        await message.answer("Вы еще не зарегистрированы. Используйте команду /start для начала.")
        return

    # Inform user about the resume upload
    await message.answer(
        "Пожалуйста, отправьте файл вашего резюме (PDF, DOCX, DOC, TXT). "
        "Поддерживаются следующие форматы: PDF, Word документы, текстовые файлы.\n\n"
        "Рекомендуемый размер файла: до 5 МБ."
    )
    await state.set_state(ResumeStates.waiting_for_resume)

    log_info(f"User {tg_user_id} initiated resume upload", user_id=tg_user_id)


@router.message(ResumeStates.waiting_for_resume, F.document)
async def process_resume_document(message: Message, state: FSMContext):
    """
    Process the resume document uploaded by the user
    """
    if not message.from_user:
        return

    tg_user_id = message.from_user.id
    document = message.document

    # Check file type and size
    allowed_mime_types = [
        'application/pdf',           # PDF
        'application/msword',        # DOC
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',  # DOCX
        'text/plain',                # TXT
        'application/vnd.oasis.opendocument.text'  # ODT
    ]

    file_size_mb = document.file_size / (1024 * 1024) if document.file_size else 0

    # Validate file size (max 5 MB)
    if file_size_mb > 5:
        await message.answer("Файл слишком большой. Пожалуйста, загрузите файл размером до 5 МБ.")
        return

    # Validate file type
    if document.mime_type not in allowed_mime_types:
        await message.answer(
            "Неподдерживаемый формат файла. Пожалуйста, загрузите PDF, DOC, DOCX, TXT или ODT файл."
        )
        return

    # Get file info
    filename = document.file_name or f"resume_{tg_user_id}"
    file_id = document.file_id

    # Create uploads directory if it doesn't exist
    uploads_dir = Path("uploads")
    uploads_dir.mkdir(exist_ok=True)

    # Create user-specific directory
    user_dir = uploads_dir / f"user_{tg_user_id}"
    user_dir.mkdir(exist_ok=True)

    # Construct the file path
    file_extension = os.path.splitext(filename)[1]
    if not file_extension:
        # Determine extension based on MIME type
        if document.mime_type == 'application/pdf':
            file_extension = '.pdf'
        elif document.mime_type == 'application/msword':
            file_extension = '.doc'
        elif document.mime_type == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document':
            file_extension = '.docx'
        elif document.mime_type == 'text/plain':
            file_extension = '.txt'
        elif document.mime_type == 'application/vnd.oasis.opendocument.text':
            file_extension = '.odt'

    file_path = user_dir / f"{filename}{file_extension}"

    # Save file info to database
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.update_user_resume(
            tg_user_id=tg_user_id,
            resume_path=str(file_path),
            filename=filename,
            mime_type=document.mime_type,
            file_size=document.file_size
        )

    if user:
        await message.answer(
            f"Ваше резюме '{filename}' успешно загружено и сохранено!\n\n"
            f"Размер файла: {file_size_mb:.2f} МБ\n"
            f"Тип файла: {document.mime_type}\n\n"
            f"Теперь вы можете использовать ваше загруженное резюме при подаче заявок."
        )
        log_info(f"Resume uploaded for user {tg_user_id}", user_id=tg_user_id, filename=filename)
    else:
        await message.answer("Произошла ошибка при сохранении резюме. Пожалуйста, попробуйте снова.")
        log_info(f"Failed to upload resume for user {tg_user_id}", user_id=tg_user_id)

    await state.clear()


@router.message(ResumeStates.waiting_for_resume)
async def resume_wrong_format(message: Message, state: FSMContext):
    """
    Handle case when user sends something that is not a document
    """
    await message.answer(
        "Пожалуйста, отправьте файл вашего резюме в формате PDF, DOC, DOCX или TXT.\n\n"
        "Используйте команду /upload_resume для загрузки резюме."
    )


@router.message(Command("view_resume"))
async def view_resume_command(message: Message):
    """
    Handle /view_resume command - show information about uploaded resume
    """
    if not message.from_user:
        return

    tg_user_id = message.from_user.id

    # Check if user is registered
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)

    if not user:
        await message.answer("Вы еще не зарегистрированы. Используйте команду /start для начала.")
        return

    if user.resume_path and user.resume_filename:
        file_size_mb = (user.resume_file_size or 0) / (1024 * 1024) if user.resume_file_size else 0
        await message.answer(
            f"Информация о вашем резюме:\n\n"
            f"Имя файла: {user.resume_filename}\n"
            f"Тип файла: {user.resume_mime_type}\n"
            f"Размер файла: {file_size_mb:.2f} МБ\n"
            f"Путь к файлу: {user.resume_path}\n\n"
            f"Для загрузки нового резюме используйте команду /upload_resume\n"
            f"Для удаления текущего резюме используйте команду /remove_resume"
        )
    else:
        await message.answer(
            "Вы еще не загрузили резюме.\n\n"
            "Используйте команду /upload_resume чтобы загрузить ваше резюме."
        )


@router.message(Command("remove_resume"))
async def remove_resume_command(message: Message):
    """
    Handle /remove_resume command - remove uploaded resume
    """
    if not message.from_user:
        return

    tg_user_id = message.from_user.id

    # ВСЕ операции в одной сессии БД!
    async for session in get_db_session():
        user_repo = UserRepository(session)

        # Получаем пользователя
        user = await user_repo.get_user_by_tg_id(tg_user_id)

        if not user:
            await message.answer("Вы еще не зарегистрированы. Используйте команду /start для начала.")
            return

        if not user.resume_path:
            await message.answer(
                "У вас нет загруженного резюме.\n\n"
                "Используйте команду /upload_resume чтобы загрузить ваше резюме."
            )
            return

        try:
            # Сохраняем путь к файлу перед удалением из базы
            resume_file_path = user.resume_path

            # Удаляем резюме из базы данных - используем ТУ ЖЕ СЕССИЮ!
            user = await user_repo.remove_user_resume(tg_user_id)

            if not user:
                await message.answer("Произошла ошибка при удалении резюме из базы данных.")
                return

            # Удаляем физический файл
            file_deletion_error = None
            if resume_file_path:
                file_path = Path(resume_file_path)
                if file_path.exists():
                    try:
                        file_path.unlink()
                        log_info(f"Resume file deleted: {resume_file_path}", user_id=tg_user_id)
                    except Exception as e:
                        file_deletion_error = e
                        log_info(f"Error deleting resume file: {str(e)}", user_id=tg_user_id)
                else:
                    log_info(f"Resume file not found: {resume_file_path}", user_id=tg_user_id)

            # Всегда отправляем сообщение об успехе, даже если файл не удалось удалить
            await message.answer("Ваше резюме успешно удалено из системы.")

            # Логируем успешное удаление из базы
            log_info(f"Resume removed for user {tg_user_id}", user_id=tg_user_id)

        except Exception as e:
            log_info(f"Error removing resume: {str(e)}", user_id=tg_user_id)
            await message.answer("Произошла ошибка при удалении резюме. Пожалуйста, попробуйте позже.")


def register_resume_handlers(dp):
    """
    Register resume upload handlers
    """
    dp.include_router(router)

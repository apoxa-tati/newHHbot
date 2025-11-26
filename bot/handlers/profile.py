from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from bot.db.database import get_db_session
from bot.db.user_repository import UserRepository
from .profile_states import ProfileStates


router = Router()


@router.message(Command("profile"))
async def profile_command(message: Message):
    """
    Handle /profile command - show user profile
    """
    if not message.from_user:
        return

    tg_user_id = message.from_user.id

    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)

    if not user:
        await message.answer("Вы еще не зарегистрированы. Используйте команду /start для начала.")
        return

    # Format profile information
    profile_text = (
        "👤 <b>Ваш профиль</b>\n\n"
        f"<b>Telegram ID:</b> {user.tg_user_id}\n"
        f"<b>Имя пользователя:</b> @{user.username or 'Не указано'}\n"
        f"<b>Имя:</b> {user.first_name or 'Не указано'}\n"
        f"<b>Фамилия:</b> {user.last_name or 'Не указано'}\n"
        f"<b>Язык:</b> {user.language_code or 'Не указано'}\n"
        f"<b>Город:</b> {user.city or 'Не указан'}\n"
        f"<b>Должность:</b> {user.desired_position or 'Не указана'}\n"
        f"<b>Опыт работы:</b> {user.experience_years or 'Не указан'} лет\n"
        f"<b>Уровень:</b> {user.level or 'Не указан'}\n"
        f"<b>Образование:</b> {user.education or 'Не указано'}\n"
        f"{'<b>Навыки:</b> ' + ', '.join(user.skills) if user.skills else '<b>Навыки:</b> Не указаны'}\n"
        f"<b>Дата регистрации:</b> {user.created_at.strftime('%d.%m.%Y %H:%M') if user.created_at else 'Не указана'}\n"
        f"<b>Профиль заполнен:</b> {'Да' if user.profile_complete else 'Нет'}\n"
    )

    await message.answer(profile_text)


@router.message(Command("create_profile"))
async def create_profile_command(message: Message, state: FSMContext):
    """
    Handle /create_profile command - start profile creation process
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

    await state.set_state(ProfileStates.waiting_for_position)
    await message.answer(
        "Давайте создадим ваш профиль для поиска работы!\n\n"
        "Введите должность, которую вы ищете (например: Python-разработчик, менеджер, аналитик и т.д.):\n\n"
        "Для отмены введите команду /cancel"
    )


@router.message(ProfileStates.waiting_for_position)
async def process_position(message: Message, state: FSMContext):
    """
    Process the desired position
    """
    if not message.from_user:
        return

    position = message.text

    # Validate input
    if len(position.strip()) < 2:
        await message.answer("Пожалуйста, введите корректное название должности (минимум 2 символа).")
        return

    await state.update_data(position=position)
    await state.set_state(ProfileStates.waiting_for_experience)
    await message.answer(
        f"Отлично! Вы указали должность: <b>{position}</b>\n\n"
        "Теперь укажите ваш опыт работы в годах (только число):"
    )


@router.message(ProfileStates.waiting_for_experience)
async def process_experience(message: Message, state: FSMContext):
    """
    Process the years of experience
    """
    if not message.from_user:
        return

    experience_text = message.text

    # Validate input
    try:
        experience = int(experience_text)
        if experience < 0 or experience > 50:
            raise ValueError("Недопустимый диапазон опыта")
    except ValueError:
        await message.answer("Пожалуйста, введите корректное количество лет опыта (число от 0 до 50).")
        return

    await state.update_data(experience=experience)
    await state.set_state(ProfileStates.waiting_for_skills)
    await message.answer(
        f"Ваш опыт: <b>{experience} лет</b>\n\n"
        "Теперь перечислите ваши ключевые навыки через запятую (например: Python, SQL, Git, Scrum):"
    )


@router.message(ProfileStates.waiting_for_skills)
async def process_skills(message: Message, state: FSMContext):
    """
    Process the skills
    """
    if not message.from_user:
        return

    skills_text = message.text

    # Validate input
    if len(skills_text.strip()) < 2:
        await message.answer("Пожалуйста, укажите хотя бы один навык.")
        return

    # Split and clean skills
    skills_list = [skill.strip() for skill in skills_text.split(",") if skill.strip()]

    if not skills_list:
        await message.answer("Пожалуйста, укажите хотя бы один навык.")
        return

    await state.update_data(skills=skills_list)
    await state.set_state(ProfileStates.waiting_for_level)
    await message.answer(
        f"Ваши навыки: <b>{', '.join(skills_list)}</b>\n\n"
        "Укажите ваш уровень (Junior, Middle, Senior, Lead и др.):"
    )


@router.message(ProfileStates.waiting_for_level)
async def process_level(message: Message, state: FSMContext):
    """
    Process the level
    """
    if not message.from_user:
        return

    level = message.text

    # Validate input
    if len(level.strip()) < 2:
        await message.answer("Пожалуйста, укажите ваш уровень (Junior, Middle, Senior, Lead и др.).")
        return

    await state.update_data(level=level)
    await state.set_state(ProfileStates.waiting_for_education)
    await message.answer(
        f"Ваш уровень: <b>{level}</b>\n\n"
        "Теперь укажите ваше образование (например: Высшее, Среднее специальное, Бакалавр информационных систем и т.д.):"
    )


@router.message(ProfileStates.waiting_for_education)
async def process_education(message: Message, state: FSMContext):
    """
    Process the education
    """
    if not message.from_user:
        return

    education = message.text

    # Validate input
    if len(education.strip()) < 2:
        await message.answer("Пожалуйста, укажите ваше образование.")
        return

    await state.update_data(education=education)

    # Get all collected data
    user_data = await state.get_data()

    # Update user profile in database
    tg_user_id = message.from_user.id
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.update_user_profile(
            tg_user_id=tg_user_id,
            desired_position=user_data.get('position'),
            experience_years=user_data.get('experience'),
            skills=user_data.get('skills'),
            level=user_data.get('level'),
            education=user_data.get('education'),
            profile_complete=1  # Mark profile as complete
        )

    if user:
        await message.answer(
            "🎉 Поздравляем! Ваш профиль успешно создан и заполнен!\n\n"
            "<b>Ваши данные:</b>\n"
            f"• Должность: {user.desired_position}\n"
            f"• Опыт: {user.experience_years} лет\n"
            f"• Навыки: {', '.join(user.skills) if user.skills else 'Не указаны'}\n"
            f"• Уровень: {user.level}\n"
            f"• Образование: {user.education}\n\n"
            "Теперь вы можете использовать команду /search для поиска вакансий, соответствующих вашему профилю!"
        )
    else:
        await message.answer("Произошла ошибка при сохранении профиля. Пожалуйста, попробуйте снова.")

    await state.clear()


@router.message(Command("cancel"))
async def cancel_handler(message: Message, state: FSMContext):
    """
    Allow user to cancel the profile creation process
    """
    current_state = await state.get_state()
    if current_state is None:
        return

    await state.clear()
    await message.answer("Создание профиля отменено. Вы можете начать снова с помощью команды /create_profile")
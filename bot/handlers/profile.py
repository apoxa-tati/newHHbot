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
        f"<b>Минимальная зарплата:</b> {user.min_salary or 'Не указана'}\n"
        f"<b>Удалённая работа:</b> {'Да' if user.remote_work else 'Нет'}\n"
        f"<b>Тип занятости:</b> {get_employment_type_text(user.employment_type) if user.employment_type else 'Не указан'}\n"
        f"<b>Опыт работы:</b> {user.experience_years or 'Не указан'} лет\n"
        f"<b>Уровень:</b> {user.level or 'Не указан'}\n"
        f"<b>Образование:</b> {user.education or 'Не указано'}\n"
        f"<b>Компания:</b> {get_company_preferences_text(user.direct_employers_only, user.company_size, user.top_companies_only)}\n"
        f"{'<b>Навыки:</b> ' + ', '.join(user.skills) if user.skills else '<b>Навыки:</b> Не указаны'}\n"
        f"<b>Свежесть вакансий:</b> {user.vacancy_freshness_days or 3} дней\n"
        f"<b>Дата регистрации:</b> {user.created_at.strftime('%d.%m.%Y %H:%M') if user.created_at else 'Не указана'}\n"
        f"<b>Профиль заполнен:</b> {'Да' if user.profile_complete else 'Нет'}\n"
    )

    await message.answer(profile_text)


def get_employment_type_text(employment_type: int) -> str:
    """Get text representation of employment type"""
    employment_types = {
        1: "Полная занятость",
        2: "Частичная занятость",
        3: "Удалённая работа"
    }
    return employment_types.get(employment_type, "Не указан")


def get_company_preferences_text(direct_employers_only: int, company_size: int, top_companies_only: int) -> str:
    """Get text representation of company preferences"""
    preferences = []

    if direct_employers_only:
        preferences.append("Только прямые работодатели")

    if company_size == 1:
        preferences.append("Маленькие компании")
    elif company_size == 2:
        preferences.append("Средние компании")
    elif company_size == 3:
        preferences.append("Крупные компании")

    if top_companies_only:
        preferences.append("ТОП-компании")

    return ", ".join(preferences) if preferences else "Не указаны"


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
    await state.set_state(ProfileStates.waiting_for_city)
    await message.answer(
        f"Отлично! Вы указали должность: <b>{position}</b>\n\n"
        "Теперь укажите город, в котором вы хотите искать работу (например: Москва, Санкт-Петербург, Новосибирск):"
    )


@router.message(ProfileStates.waiting_for_city)
async def process_city(message: Message, state: FSMContext):
    """
    Process the city
    """
    if not message.from_user:
        return

    city = message.text

    # Validate input
    if len(city.strip()) < 2:
        await message.answer("Пожалуйста, введите корректное название города (минимум 2 символа).")
        return

    await state.update_data(city=city)
    await state.set_state(ProfileStates.waiting_for_min_salary)
    await message.answer(
        f"Город: <b>{city}</b>\n\n"
        "Укажите минимальную зарплату, которую вы хотите получать (в рублях, только число):"
    )


@router.message(ProfileStates.waiting_for_min_salary)
async def process_min_salary(message: Message, state: FSMContext):
    """
    Process the minimum salary
    """
    if not message.from_user:
        return

    salary_text = message.text

    # Validate input
    try:
        min_salary = int(salary_text)
        if min_salary < 0:
            raise ValueError("Зарплата не может быть отрицательной")
    except ValueError:
        await message.answer("Пожалуйста, введите корректное значение зарплаты (число).")
        return

    await state.update_data(min_salary=min_salary)
    await state.set_state(ProfileStates.waiting_for_remote_work)
    await message.answer(
        f"Минимальная зарплата: <b>{min_salary}</b>\n\n"
        "Укажите, рассматриваете ли вы удалённую работу? Введите:\n"
        "1 - да, рассматриваю удалённую работу\n"
        "0 - нет, ищу работу в офисе\n"
        "2 - предпочитаю гибридный формат"
    )


@router.message(ProfileStates.waiting_for_remote_work)
async def process_remote_work(message: Message, state: FSMContext):
    """
    Process the remote work preference
    """
    if not message.from_user:
        return

    remote_work_text = message.text

    # Validate input
    try:
        remote_work = int(remote_work_text)
        if remote_work not in [0, 1, 2]:
            raise ValueError("Недопустимое значение")
    except ValueError:
        await message.answer("Пожалуйста, введите 0, 1 или 2:\n"
                            "0 - ищу работу в офисе\n"
                            "1 - рассматриваю удалённую работу\n"
                            "2 - предпочитаю гибридный формат")
        return

    await state.update_data(remote_work=remote_work)
    await state.set_state(ProfileStates.waiting_for_vacancy_freshness)
    await message.answer(
        f"Удалённая работа: <b>{'Да' if remote_work == 1 else 'Нет' if remote_work == 0 else 'Гибридный формат'}</b>\n\n"
        "Укажите, насколько свежими должны быть вакансии (в днях, от 1 до 30):"
    )


@router.message(ProfileStates.waiting_for_vacancy_freshness)
async def process_vacancy_freshness(message: Message, state: FSMContext):
    """
    Process the vacancy freshness preference
    """
    if not message.from_user:
        return

    freshness_text = message.text

    # Validate input
    try:
        freshness = int(freshness_text)
        if freshness < 1 or freshness > 30:
            raise ValueError("Недопустимый диапазон")
    except ValueError:
        await message.answer("Пожалуйста, введите корректное количество дней (от 1 до 30).")
        return

    await state.update_data(vacancy_freshness=freshness)
    await state.set_state(ProfileStates.waiting_for_employment_type)
    await message.answer(
        f"Свежесть вакансий: <b>{freshness}</b> дней\n\n"
        "Выберите тип занятости:\n"
        "1 - Полная занятость\n"
        "2 - Частичная занятость\n"
        "3 - Удалённая работа"
    )


@router.message(ProfileStates.waiting_for_employment_type)
async def process_employment_type(message: Message, state: FSMContext):
    """
    Process the employment type preference
    """
    if not message.from_user:
        return

    employment_text = message.text

    # Validate input
    try:
        employment_type = int(employment_text)
        if employment_type not in [1, 2, 3]:
            raise ValueError("Недопустимое значение")
    except ValueError:
        await message.answer("Пожалуйста, введите 1, 2 или 3:\n"
                            "1 - Полная занятость\n"
                            "2 - Частичная занятость\n"
                            "3 - Удалённая работа")
        return

    await state.update_data(employment_type=employment_type)
    await state.set_state(ProfileStates.waiting_for_experience)
    await message.answer(
        f"Тип занятости: <b>{get_employment_type_text(employment_type)}</b>\n\n"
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
    await state.set_state(ProfileStates.waiting_for_company_preferences)
    await message.answer(
        f"Ваш опыт: <b>{experience} лет</b>\n\n"
        "Выберите предпочтения по компаниям. Введите числа через запятую:\n"
        "1 - Только прямые работодатели\n"
        "2 - Размер компании: 1 - маленькая, 2 - средняя, 3 - крупная (одно из значений)\n"
        "3 - Только ТОП-компании\n\n"
        "Пример: 1, 2, 3 (все предпочтения)\n"
        "Пример: 1, 2 (только прямые работодатели и средняя компания)\n"
        "Пример: 0 (без предпочтений)"
    )


@router.message(ProfileStates.waiting_for_company_preferences)
async def process_company_preferences(message: Message, state: FSMContext):
    """
    Process the company preferences
    """
    if not message.from_user:
        return

    preferences_text = message.text
    tg_user_id = message.from_user.id

    # Parse preferences
    try:
        prefs = [int(x.strip()) for x in preferences_text.split(",") if x.strip()]
        if len(prefs) == 1 and prefs[0] == 0:  # No preferences
            prefs = []
    except ValueError:
        await message.answer("Пожалуйста, введите числа через запятую, как показано в примере.")
        return

    # Initialize defaults
    direct_employers_only = 0
    company_size = None
    top_companies_only = 0

    for pref in prefs:
        if pref == 1:  # Only direct employers
            direct_employers_only = 1
        elif pref == 2:  # Company size - need to ask for specific size
            # In this implementation we'll just add this as a prompt
            pass
        elif pref == 3:  # Only top companies
            top_companies_only = 1

    # Ask for company size if preference was indicated
    if 2 in prefs:
        await state.update_data(
            direct_employers_only=direct_employers_only,
            top_companies_only=top_companies_only
        )
        await state.set_state(ProfileStates.waiting_for_company_size)
        await message.answer(
            "Выберите размер компании:\n"
            "1 - Маленькая\n"
            "2 - Средняя\n"
            "3 - Крупная"
        )
    else:
        # Continue to skills
        await state.update_data(
            direct_employers_only=direct_employers_only,
            company_size=company_size,
            top_companies_only=top_companies_only
        )
        await state.set_state(ProfileStates.waiting_for_skills)
        await message.answer(
            "Теперь перечислите ваши ключевые навыки через запятую (например: Python, SQL, Git, Scrum):"
        )


@router.message(ProfileStates.waiting_for_company_size)
async def process_company_size(message: Message, state: FSMContext):
    """
    Process the company size preference
    """
    if not message.from_user:
        return

    size_text = message.text

    # Validate input
    try:
        company_size = int(size_text)
        if company_size not in [1, 2, 3]:
            raise ValueError("Недопустимое значение")
    except ValueError:
        await message.answer("Пожалуйста, введите 1, 2 или 3:\n"
                            "1 - Маленькая\n"
                            "2 - Средняя\n"
                            "3 - Крупная")
        return

    user_data = await state.get_data()
    await state.update_data(
        company_size=company_size,
        direct_employers_only=user_data.get('direct_employers_only', 0),
        top_companies_only=user_data.get('top_companies_only', 0)
    )

    await state.set_state(ProfileStates.waiting_for_skills)
    await message.answer(
        f"Размер компании: <b>{'Маленькая' if company_size == 1 else 'Средняя' if company_size == 2 else 'Крупная'}</b>\n\n"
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
            city=user_data.get('city'),
            min_salary=user_data.get('min_salary'),
            remote_work=user_data.get('remote_work'),
            direct_employers_only=user_data.get('direct_employers_only'),
            company_size=user_data.get('company_size'),
            top_companies_only=user_data.get('top_companies_only'),
            employment_type=user_data.get('employment_type'),
            vacancy_freshness_days=user_data.get('vacancy_freshness'),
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
            f"• Город: {user.city}\n"
            f"• Минимальная зарплата: {user.min_salary}\n"
            f"• Удалённая работа: {'Да' if user.remote_work else 'Нет'}\n"
            f"• Тип занятости: {get_employment_type_text(user.employment_type)}\n"
            f"• Опыт: {user.experience_years} лет\n"
            f"• Навыки: {', '.join(user.skills) if user.skills else 'Не указаны'}\n"
            f"• Уровень: {user.level}\n"
            f"• Образование: {user.education}\n"
            f"• Компания: {get_company_preferences_text(user.direct_employers_only, user.company_size, user.top_companies_only)}\n"
            f"• Свежесть вакансий: {user.vacancy_freshness_days} дней\n\n"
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
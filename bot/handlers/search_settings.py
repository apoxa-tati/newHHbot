from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from bot.db.database import get_db_session
from bot.db.user_repository import UserRepository
from .search_settings_states import SearchSettingsStates


router = Router()


@router.message(Command("search_settings"))
async def search_settings_command(message: Message, state: FSMContext):
    """
    Handle /search_settings command - start search settings configuration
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

    # Show current settings and options to configure
    current_settings = user.search_settings or {}
    settings_text = (
        "🔧 <b>Настройки поиска вакансий</b>\n\n"
        f"<b>Желаемая должность:</b> {current_settings.get('position', 'Не указана')}\n"
        f"<b>Город:</b> {current_settings.get('city', 'Не указан')}\n"
        f"<b>Минимальная зарплата:</b> {current_settings.get('min_salary', 'Не указана')}\n"
        f"<b>Тип занятости:</b> {', '.join(current_settings.get('employment_types', [])) if current_settings.get('employment_types') else 'Не указан'}\n"
        f"<b>Опыт работы:</b> {current_settings.get('experience', 'Не указан')}\n\n"
        "Выберите, что вы хотите настроить:"
    )

    # Create inline keyboard for settings options
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    keyboard = InlineKeyboardBuilder()

    keyboard.button(text="🔍 Должность", callback_data="setting_position")
    keyboard.button(text="📍 Город", callback_data="setting_city")
    keyboard.button(text="💰 Мин. зарплата", callback_data="setting_min_salary")
    keyboard.button(text="⏱ Свежесть вакансий", callback_data="setting_freshness")
    keyboard.button(text="💼 Тип занятости", callback_data="setting_employment")
    keyboard.button(text="📅 Опыт работы", callback_data="setting_experience")
    keyboard.button(text="🏢 Настройки компании", callback_data="setting_company")
    keyboard.button(text="🤖 Настройки LLM", callback_data="setting_llm")
    keyboard.button(text="❌ Закрыть", callback_data="setting_cancel")

    keyboard.adjust(2)

    await message.answer(settings_text, reply_markup=keyboard.as_markup())
    await state.set_state(SearchSettingsStates.waiting_for_position)


@router.callback_query(F.data.startswith("setting_"))
async def process_setting_selection(callback: CallbackQuery, state: FSMContext):
    """
    Process the user's setting selection
    """
    setting_type = callback.data.replace("setting_", "")

    if setting_type == "position":
        await state.set_state(SearchSettingsStates.waiting_for_position)
        await callback.message.edit_text("Введите желаемую должность (например: Python-разработчик):")
    elif setting_type == "city":
        await state.set_state(SearchSettingsStates.waiting_for_city)
        await callback.message.edit_text("Введите город для поиска вакансий:")
    elif setting_type == "min_salary":
        await state.set_state(SearchSettingsStates.waiting_for_min_salary)
        await callback.message.edit_text("Введите минимальную зарплату в рублях (только число):")
    elif setting_type == "freshness":
        await state.set_state(SearchSettingsStates.waiting_for_vacancy_freshness)
        await callback.message.edit_text("Введите 'свежесть' вакансий в днях (1-3 дня, введите число):")
    elif setting_type == "employment":
        await state.set_state(SearchSettingsStates.waiting_for_employment_type)
        employment_options = (
            "Выберите тип занятости:\n\n"
            "1. Полная занятость\n"
            "2. Частичная занятость\n"
            "3. Удаленная работа\n"
            "4. Проектная работа\n\n"
            "Введите номер(а) через запятую (например: 1,3):"
        )
        await callback.message.edit_text(employment_options)
    elif setting_type == "experience":
        await state.set_state(SearchSettingsStates.waiting_for_experience)
        experience_options = (
            "Выберите требуемый опыт работы:\n\n"
            "1. Без опыта\n"
            "2. От 1 года до 3 лет\n"
            "3. От 3 до 6 лет\n"
            "4. Более 6 лет\n\n"
            "Введите номер варианта:"
        )
        await callback.message.edit_text(experience_options)
    elif setting_type == "company":
        await state.set_state(SearchSettingsStates.waiting_for_company_settings)
        company_options = (
            "Настройки компании:\n\n"
            "1. Только прямые работодатели\n"
            "2. Маленькие компании\n"
            "3. Средние компании\n"
            "4. Крупные компании\n"
            "5. Только ТОП-компании\n\n"
            "Введите номер(а) через запятую (например: 1,5):"
        )
        await callback.message.edit_text(company_options)
    elif setting_type == "llm":
        await state.set_state(SearchSettingsStates.waiting_for_llm_base_url)
        await callback.message.edit_text("Введите Base URL для вашего LLM (например: https://api.openai.com/v1):")
    elif setting_type == "cancel":
        await callback.message.edit_text("Настройки поиска закрыты.")
        await state.clear()
        await callback.answer()
        return

    await callback.answer()


@router.message(SearchSettingsStates.waiting_for_position)
async def process_position_setting(message: Message, state: FSMContext):
    """
    Process the desired position setting
    """
    position = message.text.strip()

    if len(position) < 2:
        await message.answer("Пожалуйста, введите корректное название должности (минимум 2 символа).")
        return

    # Save the setting
    await state.update_data(position=position)

    # Update user's search settings
    tg_user_id = message.from_user.id
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)

        if user:
            search_settings = user.search_settings or {}
            search_settings['position'] = position
            await user_repo.update_user_search_settings(tg_user_id, search_settings)

    await message.answer(f"Желаемая должность установлена: <b>{position}</b>")
    await state.clear()


@router.message(SearchSettingsStates.waiting_for_city)
async def process_city_setting(message: Message, state: FSMContext):
    """
    Process the city setting
    """
    city = message.text.strip()

    if len(city) < 2:
        await message.answer("Пожалуйста, введите корректное название города (минимум 2 символа).")
        return

    # Save the setting
    await state.update_data(city=city)

    # Update user's search settings
    tg_user_id = message.from_user.id
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)

        if user:
            search_settings = user.search_settings or {}
            search_settings['city'] = city
            await user_repo.update_user_search_settings(tg_user_id, search_settings)

    await message.answer(f"Город поиска установлен: <b>{city}</b>")
    await state.clear()


@router.message(SearchSettingsStates.waiting_for_min_salary)
async def process_min_salary_setting(message: Message, state: FSMContext):
    """
    Process the minimum salary setting
    """
    try:
        min_salary = int(message.text.strip())
        if min_salary < 0:
            raise ValueError("Salary can't be negative")
    except ValueError:
        await message.answer("Пожалуйста, введите корректное число для минимальной зарплаты.")
        return

    # Save the setting
    await state.update_data(min_salary=min_salary)

    # Update user's search settings
    tg_user_id = message.from_user.id
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)

        if user:
            search_settings = user.search_settings or {}
            search_settings['min_salary'] = min_salary
            await user_repo.update_user_search_settings(tg_user_id, search_settings)

    await message.answer(f"Минимальная зарплата установлена: <b>{min_salary}</b> руб.")
    await state.clear()


@router.message(SearchSettingsStates.waiting_for_vacancy_freshness)
async def process_vacancy_freshness_setting(message: Message, state: FSMContext):
    """
    Process the vacancy freshness setting
    """
    try:
        freshness = int(message.text.strip())
        if freshness < 1 or freshness > 30:
            raise ValueError("Freshness should be between 1 and 30 days")
    except ValueError:
        await message.answer("Пожалуйста, введите число дней (от 1 до 30).")
        return

    # Save the setting
    await state.update_data(vacancy_freshness=freshness)

    # Update user's search settings
    tg_user_id = message.from_user.id
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)

        if user:
            search_settings = user.search_settings or {}
            search_settings['vacancy_freshness'] = freshness
            await user_repo.update_user_search_settings(tg_user_id, search_settings)

    await message.answer(f"'Свежесть' вакансий установлена: <b>{freshness}</b> дней")
    await state.clear()


@router.message(SearchSettingsStates.waiting_for_employment_type)
async def process_employment_type_setting(message: Message, state: FSMContext):
    """
    Process the employment type setting
    """
    employment_types_map = {
        '1': 'Полная занятость',
        '2': 'Частичная занятость',
        '3': 'Удаленная работа',
        '4': 'Проектная работа'
    }

    try:
        selected_numbers = [num.strip() for num in message.text.split(',')]
        selected_types = []
        for num in selected_numbers:
            if num in employment_types_map:
                selected_types.append(employment_types_map[num])
        if not selected_types:
            raise ValueError("Invalid selection")
    except Exception:
        await message.answer(
            "Пожалуйста, введите номер(а) через запятую (например: 1,3).\n\n"
            "1. Полная занятость\n"
            "2. Частичная занятость\n"
            "3. Удаленная работа\n"
            "4. Проектная работа"
        )
        return

    # Save the setting
    await state.update_data(employment_types=selected_types)

    # Update user's search settings
    tg_user_id = message.from_user.id
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)

        if user:
            search_settings = user.search_settings or {}
            search_settings['employment_types'] = selected_types
            await user_repo.update_user_search_settings(tg_user_id, search_settings)

    await message.answer(f"Тип занятости установлен: <b>{', '.join(selected_types)}</b>")
    await state.clear()


@router.message(SearchSettingsStates.waiting_for_experience)
async def process_experience_setting(message: Message, state: FSMContext):
    """
    Process the experience setting
    """
    experience_map = {
        '1': 'Нет опыта',
        '2': 'От 1 года до 3 лет',
        '3': 'От 3 до 6 лет',
        '4': 'Более 6 лет'
    }

    try:
        selected_num = message.text.strip()
        if selected_num not in experience_map:
            raise ValueError("Invalid selection")
        selected_experience = experience_map[selected_num]
    except Exception:
        await message.answer(
            "Пожалуйста, введите номер варианта.\n\n"
            "1. Нет опыта\n"
            "2. От 1 года до 3 лет\n"
            "3. От 3 до 6 лет\n"
            "4. Более 6 лет"
        )
        return

    # Save the setting
    await state.update_data(experience=selected_experience)

    # Update user's search settings
    tg_user_id = message.from_user.id
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)

        if user:
            search_settings = user.search_settings or {}
            search_settings['experience'] = selected_experience
            await user_repo.update_user_search_settings(tg_user_id, search_settings)

    await message.answer(f"Опыт работы установлен: <b>{selected_experience}</b>")
    await state.clear()


@router.message(SearchSettingsStates.waiting_for_company_settings)
async def process_company_settings(message: Message, state: FSMContext):
    """
    Process the company settings
    """
    company_settings_map = {
        '1': 'only_direct_employers',
        '2': 'small_companies',
        '3': 'medium_companies',
        '4': 'large_companies',
        '5': 'top_companies'
    }

    try:
        selected_numbers = [num.strip() for num in message.text.split(',')]
        selected_settings = []
        for num in selected_numbers:
            if num in company_settings_map:
                selected_settings.append(company_settings_map[num])
        if not selected_settings:
            raise ValueError("Invalid selection")
    except Exception:
        await message.answer(
            "Пожалуйста, введите номер(а) через запятую (например: 1,5).\n\n"
            "1. Только прямые работодатели\n"
            "2. Маленькие компании\n"
            "3. Средние компании\n"
            "4. Крупные компании\n"
            "5. Только ТОП-компании"
        )
        return

    # Save the setting
    await state.update_data(company_settings=selected_settings)

    # Update user's search settings
    tg_user_id = message.from_user.id
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)

        if user:
            search_settings = user.search_settings or {}
            for setting in selected_settings:
                search_settings[setting] = True
            await user_repo.update_user_search_settings(tg_user_id, search_settings)

    settings_names = {
        'only_direct_employers': 'Только прямые работодатели',
        'small_companies': 'Маленькие компании',
        'medium_companies': 'Средние компании',
        'large_companies': 'Крупные компании',
        'top_companies': 'ТОП-компании'
    }
    
    display_settings = [settings_names[setting] for setting in selected_settings]
    await message.answer(f"Настройки компании установлены: <b>{', '.join(display_settings)}</b>")
    await state.clear()


@router.message(SearchSettingsStates.waiting_for_llm_base_url)
async def process_llm_base_url(message: Message, state: FSMContext):
    """
    Process the LLM Base URL setting
    """
    base_url = message.text.strip()

    # Basic validation for URL format
    if not base_url.startswith(('http://', 'https://')):
        await message.answer("Пожалуйста, введите корректный URL (начинающийся с http:// или https://).")
        return

    await state.update_data(llm_base_url=base_url)
    await state.set_state(SearchSettingsStates.waiting_for_llm_api_key)
    await message.answer("Введите API ключ для вашего LLM:")


@router.message(SearchSettingsStates.waiting_for_llm_api_key)
async def process_llm_api_key(message: Message, state: FSMContext):
    """
    Process the LLM API key setting
    """
    api_key = message.text.strip()

    if len(api_key) < 10:  # Basic validation
        await message.answer("Пожалуйста, введите корректный API ключ.")
        return

    await state.update_data(llm_api_key=api_key)
    await state.set_state(SearchSettingsStates.waiting_for_llm_model)
    await message.answer("Введите название модели (например: gpt-4, claude-3, и т.д.):")


@router.message(SearchSettingsStates.waiting_for_llm_model)
async def process_llm_model(message: Message, state: FSMContext):
    """
    Process the LLM model setting
    """
    model = message.text.strip()

    if len(model) < 1:
        await message.answer("Пожалуйста, введите название модели.")
        return

    # Get all collected data
    user_data = await state.get_data()

    # Update user's LLM settings
    tg_user_id = message.from_user.id
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_user_by_tg_id(tg_user_id)

        if user:
            llm_settings = user.llm_settings or {}
            llm_settings['base_url'] = user_data.get('llm_base_url')
            llm_settings['api_key'] = user_data.get('llm_api_key')
            llm_settings['model'] = model
            await user_repo.update_user_llm_settings(tg_user_id, llm_settings)

    await message.answer(
        "Настройки LLM успешно сохранены!\n\n"
        f"<b>Base URL:</b> {user_data.get('llm_base_url')}\n"
        f"<b>Model:</b> {model}"
    )
    await state.clear()
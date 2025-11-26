from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from bot.db.database import get_db_session
from bot.db.user_repository import UserRepository
from bot.services import hh_service
from bot.utils.logging import log_info

router = Router()


class StartStates(StatesGroup):
    waiting_for_city = State()


@router.message(CommandStart())
async def start_command(message: Message, state: FSMContext):
    """
    Обработка команды /start
    """
    if not message.from_user:
        return

    # Получение информации о пользователе
    tg_user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    last_name = message.from_user.last_name
    language_code = message.from_user.language_code

    # Создание пользователя в базе данных
    async for session in get_db_session():
        user_repo = UserRepository(session)
        user = await user_repo.get_or_create_user(
            tg_user_id=tg_user_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
            language_code=language_code
        )

    # Проверяем, установлен ли уже город
    if user and user.city:
        # Если город уже установлен, проверяем, заполнен ли профиль
        if user.profile_complete:
            # Если профиль заполнен, отправляем стандартное приветствие
            welcome_text = (
                f"Привет, {first_name}! 👋\n\n"
                f"Я HH Bot - ваш персональный помощник в поиске работы на hh.ru 🚀\n\n"
                f"Вот что я умею:\n"
                f"• 🔍 Поиск вакансий по ключевым словам\n"
                f"• 📍 Указание местоположения для поиска\n"
                f"• 💬 Анализ вакансий с помощью ИИ\n"
                f"• 📋 Создание сопроводительных писем и резюме\n\n"
                f"Доступные команды:\n"
                f"/search - начать поиск вакансий\n"
                f"/location - указать город для поиска\n"
                f"/profile - посмотреть профиль\n"
                f"/help - справка по командам\n\n"
                f"Чтобы начать поиск, просто введите ключевые слова или воспользуйтесь командой /search"
            )
        else:
            # Если профиль не заполнен, предлагаем заполнить
            welcome_text = (
                f"Привет, {first_name}! 👋\n\n"
                f"Я HH Bot - ваш персональный помощник в поиске работы на hh.ru 🚀\n\n"
                f"Для более точного поиска вакансий рекомендуем заполнить профиль.\n\n"
                f"Доступные команды:\n"
                f"/search - начать поиск вакансий\n"
                f"/create_profile - создать профиль для поиска работы\n"
                f"/location - указать город для поиска\n"
                f"/profile - посмотреть профиль\n"
                f"/help - справка по командам\n\n"
                f"Чтобы начать поиск, просто введите ключевые слова или воспользуйтесь командой /search"
            )
        await message.answer(welcome_text)
    else:
        # Если город не установлен, запрашиваем его
        welcome_text = (
            f"Привет, {first_name}! 👋\n\n"
            f"Я HH Bot - ваш персональный помощник в поиске работы на hh.ru 🚀\n\n"
            f"Для начала работы мне нужно знать ваш город, чтобы находить подходящие вакансии.\n\n"
            f"Пожалуйста, укажите название вашего города:"
        )

        await state.set_state(StartStates.waiting_for_city)
        await message.answer(welcome_text)

    log_info(f"Пользователь {tg_user_id} запустил бота", user_id=tg_user_id)


@router.message(StartStates.waiting_for_city)
async def process_start_city(message: Message, state: FSMContext):
    """
    Обработка ввода города при первом запуске
    """
    if not message.from_user:
        return

    city_name = message.text
    tg_user_id = message.from_user.id

    try:
        # Найти область по названию с помощью HH сервиса
        area = await hh_service.find_area_by_name(city_name)

        if not area:
            await message.answer(f"Город '{city_name}' не найден. Пожалуйста, уточните название и попробуйте снова.")
            return

        # Обновить местоположение пользователя в базе данных
        async for session in get_db_session():
            user_repo = UserRepository(session)
            user = await user_repo.update_user_location(
                tg_user_id=tg_user_id,
                city=area["name"],
                hh_area_id=int(area["id"])
            )

        if user:
            await message.answer(
                f"Ваш город установлен на: {area['name']} (ID: {area['id']})\n\n"
                f"Теперь вы можете использовать команду /search для поиска вакансий в вашем городе!\n"
                f"Рекомендуем заполнить профиль для более точного подбора вакансий: /create_profile\n\n"
                f"Доступные команды:\n"
                f"/search - начать поиск вакансий\n"
                f"/create_profile - создать профиль для поиска работы\n"
                f"/profile - посмотреть профиль\n"
                f"/help - справка по командам"
            )
        else:
            await message.answer("Произошла ошибка при сохранении вашего города. Попробуйте снова.")

        await state.clear()

    except Exception as e:
        await message.answer("Произошла ошибка при обработке вашего запроса. Пожалуйста, попробуйте снова.")
        log_info(f"Location error for user {tg_user_id}: {e}", user_id=tg_user_id, city=city_name)
        await state.clear()

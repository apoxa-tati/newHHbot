from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from bot.db.database import get_db_session
from bot.db.user_repository import UserRepository
from bot.services import hh_service
from bot.utils.logging import log_info


router = Router()


class LocationStates(StatesGroup):
    waiting_for_city = State()


@router.message(Command("location"))
async def location_command(message: Message, state: FSMContext):
    """
    Handle /location command - ask for city name
    """
    if not message.from_user:
        return
    
    await state.set_state(LocationStates.waiting_for_city)
    await message.answer("Пожалуйста, введите название вашего города для поиска вакансий:")
    
    tg_user_id = message.from_user.id
    log_info(f"User {tg_user_id} initiated location setup", user_id=tg_user_id)


@router.message(LocationStates.waiting_for_city)
async def process_location(message: Message, state: FSMContext):
    """
    Process the location provided by the user
    """
    if not message.from_user:
        return
    
    city_name = message.text
    tg_user_id = message.from_user.id
    
    try:
        # Find area by name using HH service
        area = await hh_service.find_area_by_name(city_name)
        
        if not area:
            await message.answer(f"Город '{city_name}' не найден. Пожалуйста, уточните название и попробуйте снова.")
            return
        
        # Update user's location in database
        async for session in get_db_session():
            user_repo = UserRepository(session)
            user = await user_repo.update_user_location(
                tg_user_id=tg_user_id,
                city=area["name"],
                hh_area_id=int(area["id"])
            )
        
        if user:
            await message.answer(f"Ваш город установлен на: {area['name']} (ID: {area['id']})")
            log_info(f"User {tg_user_id} location set to {area['name']}", user_id=tg_user_id, city=area["name"])
        else:
            await message.answer("Произошла ошибка при сохранении вашего города. Попробуйте снова.")
        
        await state.clear()
        
    except Exception as e:
        await message.answer("Произошла ошибка при обработке вашего запроса. Пожалуйста, попробуйте снова.")
        log_info(f"Location error for user {tg_user_id}: {e}", user_id=tg_user_id, city=city_name)
        await state.clear()
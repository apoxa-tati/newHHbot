from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command


router = Router()


@router.message(Command("help"))
async def help_command(message: Message):
    """
    Handle /help command
    """
    help_text = (
        "🤖 <b>HH Bot - Помощь</b>\n\n"
        
        "<b>Доступные команды:</b>\n"
        "/start - начать работу с ботом\n"
        "/search - начать поиск вакансий\n"
        "/location - указать город для поиска\n"
        "/profile - посмотреть и настроить профиль\n"
        "/help - показать это сообщение\n\n"
        
        "<b>Как пользоваться ботом:</b>\n"
        "1. Используйте /location чтобы указать ваш город\n"
        "2. Используйте /search чтобы начать поиск вакансий\n"
        "3. Можно просто отправить текстовое сообщение с поисковым запросом\n\n"
        
        "<b>Функции бота:</b>\n"
        "• 🔍 Поиск вакансий на hh.ru\n"
        "• 📍 Фильтрация по локации\n"
        "• 📅 Пагинация результатов\n"
        "• 💬 Анализ вакансий с помощью ИИ\n"
        "• 📋 Генерация сопроводительных писем и резюме\n\n"
        
        "Если у вас есть вопросы, просто напишите нам!"
    )
    
    await message.answer(help_text)
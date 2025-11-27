"""
Основной модуль бота.
"""

class Bot:
    """Класс бота для управления приложением."""

    def __init__(self):
        self.name = "JobBot"

    async def start(self):
        """Запуск бота."""
        print("Bot started")

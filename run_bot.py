"""
Запуск HH бота
"""
import asyncio
from main import main


if __name__ == "__main__":
    print("Запуск HH Bot...")
    print("Для остановки нажмите Ctrl+C")
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nБот остановлен пользователем")
    except Exception as e:
        print(f"Ошибка при работе бота: {e}")
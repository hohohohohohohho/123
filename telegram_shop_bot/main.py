import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties

from config import BOT_TOKEN
from handlers import common, admin_panel, user_panel, payments
from utils.db import init_db

async def main():
    # Настройка логгирования
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s")

    # Инициализация бота и диспетчера
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher(storage=MemoryStorage())

    # Инициализация "базы данных"
    await init_db()

    # Регистрация роутеров
    dp.include_router(common.router)
    dp.include_router(admin_panel.router)
    dp.include_router(user_panel.router)
    dp.include_router(payments.router)

    # Запуск бота
    print("Bot is starting...")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("Bot stopped")
# ВАЖНО: Добавьте эту функцию в main.py, чтобы корректно закрывать сессию
# async def on_shutdown(dp: Dispatcher):
#     await cryptopay.close()
#
# if __name__ == "__main__":
#     dp.shutdown.register(on_shutdown) # <-- Добавить эту строку перед start_polling
#     asyncio.run(main())
import sys
import asyncio
import os
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher

from bot.handlers import routers
from database import drop_db, create_db, session_maker

from bot.middlewares import DataBaseSession
from logger import get_logger
from manager import TaskManager

load_dotenv()

logger = get_logger("main")
bot = Bot(token=os.getenv("TOKEN"))
dp = Dispatcher()
task_manager = TaskManager(bot)

for router in routers:
    dp.include_router(router)

async def on_startup():
    try:
        await create_db()
    except Exception as e:
        logger.error(f'Не удалось подключиться к базе данных\n{e}')
        sys.exit(1)
    await task_manager.start_all_tasks()
    logger.info('Бот запущен')

async def on_shutdown():
    await task_manager.stop_all_tasks()
    await bot.session.close()
    logger.info('Бот завершил работу')

async def main():
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    dp.update.middleware(DataBaseSession(session_pool=session_maker, task_manager=task_manager))

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass


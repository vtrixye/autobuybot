from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from sqlalchemy.ext.asyncio import async_sessionmaker
from manager import TaskManager

class DataBaseSession(BaseMiddleware):
    def __init__(self, session_pool: async_sessionmaker, task_manager: TaskManager):
        self.session_pool = session_pool
        self.task_manager = task_manager

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        async with self.session_pool() as session:
            data['session'] = session 
            data['task_manager'] = self.task_manager
            return await handler(event, data)

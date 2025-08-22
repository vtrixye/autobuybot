import asyncio
from typing import Dict
from sqlalchemy import select
from logger import get_logger
from database.models import Task
from aiogram import Bot
from database import session_maker
from sqlalchemy.ext.asyncio import AsyncSession
from database import orm_query

class TaskManager:
    def __init__(self, bot: Bot):
        self.bot = bot
        self.active_tasks: Dict[int, asyncio.Task] = {}
        self.logger = get_logger("task_manager")
        self.PERMANENT_GIFT_IDS = {'5168043875654172773', '5170690322832818290',
                                   '5170521118301225164', '5170144170496491616',
                                   '5170314324215857265', '5170564780938756245',
                                   '6028601630662853006', '5170250947678437525',
                                   '5168103777563050263', '5170145012310081615',
                                   '5170233102089322756'
        }
    async def start_task(self, task_id: int):
        if task_id not in self.active_tasks:
            self.active_tasks[task_id] = asyncio.create_task(self._task_loop(task_id))
            self.logger.info(f"Задача {task_id} запущена")

    async def start_all_tasks(self):
        async with session_maker() as session:
            result = await session.execute(select(Task).where(Task.autobuy_state == True))
            for task in result.scalars():
                await self.start_task(task.task_id)

    async def stop_all_tasks(self):
        for task in self.active_tasks.values():
            task.cancel()
        self.active_tasks.clear()
        self.logger.info("Все задачи остановлены")

    async def _task_loop(self, task_id: int):
        while True:
            try:
                async with session_maker() as session:
                    task = await session.get(Task, task_id)
                    
                    if not task or not task.autobuy_state:
                        break
                        
                    await self._task_logic(task, session)

                await asyncio.sleep(5)

            except Exception as e:
                self.logger.error(f"Ошибка в задаче {task_id}: {str(e)}")
                await asyncio.sleep(1)

        self.active_tasks.pop(task_id, None)
        self.logger.info(f"Задача {task_id} завершена")
    
    async def get_new_gifts(self):
        try:
            all_gifts = await self.bot.get_available_gifts()
            
            new_gifts = [
                gift for gift in all_gifts.gifts
                if gift.id not in self.PERMANENT_GIFT_IDS
            ]
            
            return sorted(new_gifts, key=lambda x: x.star_count, reverse=True)
            
        except Exception as e:
            self.logger.error(f"Ошибка при получении списка подарков: {str(e)}")
            return []
        
    async def _task_logic(self, task: Task, session: AsyncSession):

        if task.deposit < task.min_price:
            task.autobuy_state = False
            await session.commit()
            return
        
        recipient = task.recipient if task.recipient else task.user_id
        
        try:
            gifts = await self.get_new_gifts()

            if not gifts:
                return
            
            # self.bot.send_message(task.user_id, "🚨ALARM🚨 Подарки вышли 🚨ALARM🚨")

            for gift in gifts:
                if gift.star_count > task.deposit:
                    continue
                
                if task.min_price <= gift.star_count <= task.max_price and \
                task.min_supply <= gift.total_count <= task.max_supply:
                    task.deposit -= gift.star_count
                    await session.commit()

                    #await self.bot.send_message(task.user_id, f"{gift.sticker.emoji} {gift.star_count}")

                    self.logger.info(f'Покупка подарка {gift.id} {gift.star_count}⭐️ Получатель: {recipient}, Номер задачи: {task.task_id}')

                    await orm_query.orm_create_purchase(
                        session=session, user_id=task.user_id, gift_id=gift.id, price=gift.star_count, recipient=task.recipient
                        )
                    
                    return await self.bot.send_gift(gift_id=gift.id, chat_id=recipient)
                
                 
        except Exception as e:
            self.logger.error(f"Ошибка в _task_logic: {str(e)}")

from sqlalchemy.ext.asyncio import AsyncSession
from .models import User, Task, Purchase, SupportTicket
from datetime import datetime
from logger import get_logger
from aiogram.types import Message
from typing import Optional
from manager import TaskManager

logger = get_logger(__name__)

async def orm_create_user(session: AsyncSession,  user_id: int, name: str, username: str = None):
    user = User(
        user_id=user_id, 
        name=name, 
        username=username,
        balance=0,
        admin=False,
        blocked=False
    )
    session.add(user)
    await session.commit()
    logger.info(f"Пользователь {name} ID: {user_id} успешно создан")

async def orm_create_task(session: AsyncSession, user_id: int):
    task = Task(
        user_id=user_id,
        recipient='',
        deposit=0,
        min_price=100,
        max_price=10000,
        min_supply=0,
        max_supply=9999999,
        autobuy_state=False
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)
    logger.info(f"Пользователь {user_id} создал задание {task.task_id}")
    return task

async def orm_create_purchase(session: AsyncSession, user_id: int, gift_id: int, price: int, recipient: str):
    purchase = Purchase(
        user_id=user_id,
        gift_id=gift_id,
        price=price,
        recipient=recipient,
        date=datetime.now()
    )
    session.add(purchase)
    await session.commit()
    await session.refresh(purchase)

async def orm_create_ticket(session: AsyncSession, message: Message):
    ticket = SupportTicket(
        user_id=message.from_user.id,
        photo_file_id=message.photo[-1].file_id if message.photo else '',
        admin_msg_id=0,
        admin_rpl_id=0,
        created_at=datetime.now()
    )
    session.add(ticket)
    await session.commit()
    await session.refresh(ticket)
    logger.info(f'Пользователь {ticket.user_id} создал тикет {ticket.id}')
    return ticket


async def orm_delete_task(session: AsyncSession, task_id: int, user_id: int) -> bool:
    task = await session.get(Task, task_id)
    user = await session.get(User, task.user_id)
    if not task:
        return False
    if task.user_id != user_id:
        logger.warning(f"Попытка удалить чужое задание: user={user_id}, task={task_id}")
        return False
    user.balance += task.deposit    
    await session.delete(task)
    await session.commit()
    logger.info(f'Задание {task_id} удалено пользователем {user_id}')

async def orm_update_recipient(session: AsyncSession, task_id: int, recipient: str = '', message: Optional[Message] = None):
    task = await session.get(Task, task_id)
    if recipient == '':
        task.recipient = ''
        await session.commit()
        logger.info(f'В задании {task_id} обновлен получатель: себе')
        return
    try:
        recipient = f'@{recipient.lstrip('@')}'
        await message.bot.get_chat(recipient)
        task.recipient = recipient
        await session.commit()
        logger.info(f'В задании {task_id} обновлен получатель: {recipient}')
        return True
    except Exception as e:
        if "chat not found" in str(e).lower():
            return False


async def orm_update_deposit(session: AsyncSession, task_id: int, amount: str) -> bool:
    task = await session.get(Task, task_id)
    user = await session.get(User, task.user_id)
    try:
        amount = int(amount)
        if not 0 <= amount <= 9_999_999:
            return 'range_error'
    except ValueError:
        return 'value_error'
    if amount > user.balance + task.deposit:
        return 'balance'
    user.balance = user.balance + task.deposit - amount
    task.deposit = amount
    await session.commit()
    logger.info(f'Изменение депозита task_id: {task_id}, сумма: {amount}')
    return "success"

async def orm_payment(session: AsyncSession, user_id: int, amount: int) -> bool:
    user = await session.get(User, user_id)
    if 100 <= amount <= 100000:
        user.balance+=int(amount * 100 / 105)
        await session.commit()
        logger.info(f'Пополнение баланса. Сумма: {amount} ID: {user_id}')
        return True
    logger.warning(f'Ошибка пополнения. Сумма: {amount} ID: {user_id}')
    return False


async def orm_edit_price(session: AsyncSession, task_id: int, setting: str, amount: str):
    task = await session.get(Task, task_id)
    try:
        amount = int(amount)
        if not 0 <= amount <= 1_000_000:
            return 'range_error'
    except ValueError:
        return 'value_error'
    if setting == 'max':
        if task.min_price > amount:
            return 'max_error'
        task.max_price = amount
    else:
        if task.max_price < amount:
            return 'min_error'
        task.min_price = amount

    await session.commit()
    logger.info(f'Пользователь ID: {task.user_id} изменил диапазон покупки (task_id: {task_id}). {setting} {amount}')
    return 'success'


async def orm_edit_supply(session: AsyncSession, task_id: int, setting: str, amount: str):
    task = await session.get(Task, task_id)
    try:
        amount = int(amount)
        if not 0<=amount<=9_999_999:
            return 'range_error'
    except ValueError:
        return 'value_error'
    if setting == 'max':
        if task.min_supply > amount:
            return 'max_error'
        task.max_supply = amount
    else:
        if task.max_supply < amount:
            return 'min_error'
        task.min_supply = amount

    await session.commit()
    logger.info(f'Пользователь ID: {task.user_id} изменил диапазон саплая (task_id: {task_id}). {setting} {amount}')
    return 'success'

async def orm_autobuy_on(task_id: int, task_manager: TaskManager, session: AsyncSession):
    task = await session.get(Task, task_id)
    task.autobuy_state = True
    await session.commit()
    await task_manager.start_task(task_id=task_id)
    return

async def orm_autobuy_off(task_id: int, task_manager: TaskManager, session: AsyncSession):
    task = await session.get(Task, task_id)
    task.autobuy_state = False
    await session.commit()
    return

async def orm_delete_ticket(session: AsyncSession, ticket_id: int):
    ticket = await session.get(SupportTicket, ticket_id)
    user_id = ticket.user_id
    await session.delete(ticket)
    await session.commit()
    logger.info(f'Пользователь {user_id} удалил тикет {ticket_id}')
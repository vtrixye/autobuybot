from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database.models import Task, User

async def main_menu(session: AsyncSession, user_id: int) -> InlineKeyboardMarkup:
    keyboard = InlineKeyboardBuilder()
    keyboard.add(
        InlineKeyboardButton(text="⭐️ Top Up", callback_data="payment", style="primary"),
        InlineKeyboardButton(text="👤 Profile", callback_data="profile_menu", style="primary"),
        InlineKeyboardButton(text="⚙️ AutoBuy", callback_data="task_menu", style="primary"),
        InlineKeyboardButton(text="ℹ️ Help", callback_data="help", style="primary")
    )
    keyboard.adjust(1, 2)
    user = await session.get(User, user_id)
    if user.admin:
        keyboard.add(InlineKeyboardButton(text="🔐 Admin Panel", callback_data="admin_menu", style="primary"))
        keyboard.adjust(1, 2, 1)
    return keyboard.as_markup()

def admin_menu() -> InlineKeyboardMarkup:
    keyboard = InlineKeyboardBuilder()
    keyboard.add(
        InlineKeyboardButton(text="Users", callback_data="admin_users", style="primary"),
        InlineKeyboardButton(text="Admins", callback_data="admin_admins", style="primary"),
        InlineKeyboardButton(text="Back", callback_data="main_menu", style="primary")
    )
    keyboard.adjust(2, 1)
    return keyboard.as_markup()

def help() -> InlineKeyboardMarkup:
    keyboard = InlineKeyboardBuilder()
    keyboard.add(
        InlineKeyboardButton(text="Contact Support 🇷🇺/🇬🇧", callback_data="support", style="primary"),
        InlineKeyboardButton(text="Back", callback_data="main_menu", style="primary")
    )
    keyboard.adjust(1, 1)
    return keyboard.as_markup()

def payment(price, invoice_link):
    keyboard = InlineKeyboardBuilder()
    keyboard.add(
        InlineKeyboardButton(text=f'Pay {price}⭐️',url=invoice_link, style="primary"),
        InlineKeyboardButton(text="Back", callback_data="main_menu", style="primary")
    )
    keyboard.adjust(1)
    return keyboard.as_markup()

async def task_menu(session: AsyncSession, user_id: int) -> InlineKeyboardMarkup:
    keyboard = InlineKeyboardBuilder()
    
    keyboard.add(InlineKeyboardButton(text="New Task ➕", callback_data="create_task", style="primary"))

    tasks = await session.execute(
        select(Task).where(Task.user_id == user_id)
    )
    
    for task in tasks.scalars():

        style = "success" if task.autobuy_state else "danger"
        price_range = f"{task.min_price}-{task.max_price} ⭐️"

        keyboard.add(
            InlineKeyboardButton(
                text=f"{task.deposit}⭐️  •  {price_range}",
                callback_data=f"get_task_{task.task_id}", style=style
            )
        )
    
    keyboard.add(InlineKeyboardButton(text="Back", callback_data="main_menu", style="primary"))

    keyboard.adjust(1, 1, 1, 1, 1)

    return keyboard.as_markup()

async def task_editor(session: AsyncSession, task_id: int) -> InlineKeyboardMarkup:
    task = await session.get(Task, task_id)
    keyboard = InlineKeyboardBuilder()
    switch_text = "Turn OFF" if task.autobuy_state else "Turn ON"
    switch_callback = f'autobuy_off_{task_id}' if task.autobuy_state else f'autobuy_on_{task_id}'
    style = "success" if task.autobuy_state else "danger"
    keyboard.add(
        InlineKeyboardButton(text=switch_text, callback_data=switch_callback, style=style),
        InlineKeyboardButton(text="Min Price⭐️", callback_data=f"min_price_{task_id}", style="primary"),
        InlineKeyboardButton(text="Max Price⭐️", callback_data=f"max_price_{task_id}", style="primary"),
        InlineKeyboardButton(text="Min Supply🎁", callback_data=f"min_supply_{task_id}", style="primary"),
        InlineKeyboardButton(text="Max Supply🎁", callback_data=f"max_supply_{task_id}", style="primary"),
        InlineKeyboardButton(text="Recipient👤", callback_data=f"edit_recipient_{task_id}", style="primary"),
        InlineKeyboardButton(text="Deposit🌟", callback_data=f"edit_deposit_{task_id}", style="primary"),
        InlineKeyboardButton(text='Delete Task 🗑', callback_data=f'delete_task_{task_id}', style="primary"),
        InlineKeyboardButton(text='Back', callback_data='task_menu', style="primary")
    )

    keyboard.adjust(1, 2, 2, 2, 1, 1)

    return keyboard.as_markup()

def edit_recipient(task_id: int) -> InlineKeyboardMarkup:
    keyboard = InlineKeyboardBuilder()
    keyboard.add(
        InlineKeyboardButton(text='Send to Self', callback_data=f'set_recipient_{task_id}', style="primary"),
        InlineKeyboardButton(text='Back', callback_data=f"get_task_{task_id}", style="primary")
    )
    keyboard.adjust(1,1)

    return keyboard.as_markup()


def back_button(callback: str, text: str = 'Back') -> InlineKeyboardMarkup:
    keyboard = InlineKeyboardBuilder()
    keyboard.add(
        InlineKeyboardButton(text=text, callback_data=callback, style="primary")
    )
    return keyboard.as_markup()

def profile_menu() -> InlineKeyboardMarkup:
    keyboard = InlineKeyboardBuilder()
    keyboard.add(
        InlineKeyboardButton(text="⭐️ Top Up ", callback_data="payment", style="primary"),
        InlineKeyboardButton(text='Back', callback_data='main_menu', style="primary")
    )
    keyboard.adjust(1, 1)
    return keyboard.as_markup()

def admin_support(ticket_id: int) -> InlineKeyboardMarkup:
    keyboard = InlineKeyboardBuilder()
    keyboard.add(
        InlineKeyboardButton(text="Delete 🗑", callback_data=f"delete_ticket_{ticket_id}", style="primary")
    )
    keyboard.adjust(1)
    return keyboard.as_markup()

def delete_button(text='OK', callback='delete_message'):
    keyboard = InlineKeyboardBuilder()
    keyboard.add(
        InlineKeyboardButton(text=text, callback_data=callback, style="primary")
    )
    keyboard.adjust(1)
    return keyboard.as_markup()
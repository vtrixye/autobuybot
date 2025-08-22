from aiogram.filters import CommandStart, Command, CommandObject, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message,LabeledPrice, PreCheckoutQuery, CallbackQuery
from aiogram import Router,F
from aiogram.fsm.state import StatesGroup,State
from sqlalchemy.ext.asyncio import AsyncSession

from database.orm_query import *
from bot.filters import ChatTypeFilter, IsAdmin, IsBlocked
import bot.keyboards as kb
from bot.menu_texts import Texts

user_commands_router=Router()
user_commands_router.message.filter(ChatTypeFilter(['private']),IsBlocked())

@user_commands_router.message(CommandStart())
async def cmd_start(message:Message, session: AsyncSession):
    user = await session.get(User, message.from_user.id)

    if user is None:
        await orm_create_user(
            session=session, user_id=message.from_user.id,
            name=message.from_user.full_name, username=message.from_user.username
        )
    text = Texts.main_menu()
    keyboard = await kb.main_menu(session=session, user_id = message.from_user.id)
    await message.bot.delete_message(chat_id=message.chat.id, message_id=message.message_id)
    await message.answer(text=text, parse_mode="HTML", reply_markup=keyboard)

@user_commands_router.message(Command('business'))
async def business(message: Message):
    await message.business_connection_id
    await message.sender_business_bot
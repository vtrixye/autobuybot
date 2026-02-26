import os
from aiogram.filters import CommandStart, Command, CommandObject, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, ContentType
from aiogram import Router,F
from aiogram.fsm.state import StatesGroup,State
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta

from database.orm_query import *
from bot.filters import ChatTypeFilter, IsAdmin, IsBlocked
import bot.keyboards as kb
from bot.menu_texts import Texts
from manager import TaskManager
from dotenv import load_dotenv

load_dotenv()

ADMIN_GROUP_ID = os.getenv("ADMIN_GROUP_ID")

user_callback_router=Router()
user_callback_router.message.filter(ChatTypeFilter(['private']), IsBlocked())
user_callback_router.callback_query.filter(ChatTypeFilter(['private']), IsBlocked())

@user_callback_router.callback_query(F.data == 'task_menu')
async def task_menu(callback: CallbackQuery,session: AsyncSession):
    text = Texts.task_menu()
    keyboard = await kb.task_menu(session=session,user_id=callback.from_user.id)
    await callback.message.edit_text(text=text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@user_callback_router.callback_query(F.data == 'main_menu')
async def main_menu(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    await state.clear()
    text = Texts.main_menu()
    keyboard = await kb.main_menu(session=session, user_id = callback.from_user.id)
    await callback.message.edit_text(text=text, parse_mode="HTML", reply_markup=keyboard)
    await callback.answer()

@user_callback_router.callback_query(F.data == 'profile_menu')
async def profie_menu(callback: CallbackQuery, session: AsyncSession):
    text = await Texts.profile_menu(session=session, user_id=callback.from_user.id)
    await callback.message.edit_text(text=text, parse_mode="HTML", reply_markup=kb.profile_menu())
    await callback.answer()

@user_callback_router.callback_query(F.data == 'create_task')
async def create_task(callback: CallbackQuery, session: AsyncSession):
    stmt = select(func.count()).where(Task.user_id == callback.from_user.id)
    task_count = await session.scalar(stmt)

    if task_count and task_count >= 3:
        return await callback.answer("Task limit reached (3/3)", show_alert=True)

    new_task = await orm_create_task(session=session, user_id=callback.from_user.id)
    text = await Texts.task_editor(session=session, task_id=new_task.task_id)
    keyboard = await kb.task_editor(session=session, task_id=new_task.task_id)
    await callback.message.edit_text(text=text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@user_callback_router.callback_query(F.data.startswith('get_task_'))
async def get_task(callback: CallbackQuery, session: AsyncSession, state: FSMContext):
    await state.clear()
    task_id = int(callback.data.split('_')[-1])
    text = await Texts.task_editor(session=session, task_id=task_id)
    keyboard = await kb.task_editor(session=session, task_id=task_id)
    await callback.message.edit_text(text=text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@user_callback_router.callback_query(F.data.startswith('delete_task_'))
async def delete_task(callback: CallbackQuery, session: AsyncSession):
    task_id = int(callback.data.split('_')[-1])
    await orm_delete_task(session=session, user_id=callback.from_user.id, task_id=task_id)
    text = Texts.task_menu()
    keyboard = await kb.task_menu(session=session,user_id=callback.from_user.id)
    await callback.message.edit_text(text=text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

class EditorStates(StatesGroup):
    deposit = State()
    recipient = State()
    price = State()
    supply = State()

@user_callback_router.callback_query(F.data.startswith('edit_recipient_'))
async def edit_recipient(callback: CallbackQuery, state:FSMContext, session: AsyncSession):
    task_id = int(callback.data.split('_')[-1])
    await state.update_data(task_id=task_id, mes_id=callback.message.message_id)
    await callback.message.edit_text(
        text='Input channel username',
        reply_markup=kb.edit_recipient(task_id=task_id)
    )
    await callback.answer()
    await state.set_state(EditorStates.recipient)

@user_callback_router.message(EditorStates.recipient, F.text)
async def recipient_state(message: Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    update = await orm_update_recipient(message=message, session=session, 
                                        task_id=data['task_id'], recipient=message.text)
    if update:
        text = await Texts.task_editor(session=session, task_id=data['task_id'])
        keyboard = await kb.task_editor(session=session, task_id=data['task_id'])
        await message.bot.delete_message(chat_id=message.chat.id, message_id=message.message_id)
        await message.bot.edit_message_text(chat_id=message.chat.id, message_id=data['mes_id'], text=text, 
                                            reply_markup=keyboard, parse_mode="HTML")
        await state.clear()
    else:
        text = f'Recipient @{message.text.lstrip('@')} not found.\n\nMake sure you entered a channel tag and try again.'
        await message.bot.delete_message(chat_id=message.chat.id,message_id=message.message_id)
        await message.bot.edit_message_text(chat_id=message.chat.id, message_id=data['mes_id'],
                                            text=text, reply_markup=kb.edit_recipient(task_id=data['task_id']))
    
@user_callback_router.callback_query(F.data.contains('_price_'))
async def edit_price(callback: CallbackQuery, state:FSMContext, session: AsyncSession):
    task_id = int(callback.data.split('_')[-1])
    setting = callback.data.split('_')[0]
    setting_text = 'max' if setting == 'max' else 'min'
    await state.update_data(task_id=task_id, mes_id=callback.message.message_id, setting=setting)
    await callback.message.edit_text(
        text=f'Enter {setting_text} purchase price (incl.)',
        reply_markup=kb.back_button(callback=f'get_task_{task_id}')
    )
    await callback.answer()
    await state.set_state(EditorStates.price)

@user_callback_router.message(EditorStates.price, F.text)
async def price_state(message: Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    task = await session.get(Task, data['task_id'])
    update = await orm_edit_price(session=session, task_id=task.task_id, setting=data['setting'], amount=message.text)
    text = await Texts.price_editor(session=session, task_id=task.task_id, update=update)
    await message.bot.delete_message(chat_id=message.chat.id, message_id=message.message_id)

    if update == 'success':
        text = await Texts.task_editor(session=session, task_id=task.task_id)
        keyboard = await kb.task_editor(session=session, task_id=task.task_id)
        await message.bot.edit_message_text(chat_id=message.chat.id, message_id=data['mes_id'], text=text, 
                                            reply_markup=keyboard, parse_mode="HTML")
        await state.clear()
    else:
        await message.bot.edit_message_text(chat_id=message.chat.id, message_id=data['mes_id'], text=text, 
                                            reply_markup=kb.back_button(callback=f'get_task_{task.task_id}'))

@user_callback_router.callback_query(F.data.contains('_supply_'))
async def edit_supply(callback: CallbackQuery, state:FSMContext, session: AsyncSession):
    task_id = int(callback.data.split('_')[-1])
    setting = callback.data.split('_')[0]
    setting_text = 'max' if setting == 'max' else 'min'
    await state.update_data(task_id=task_id, mes_id=callback.message.message_id, setting=setting)
    await callback.message.edit_text(
        text=f'Enter {setting_text} gift supply (incl.)',
        reply_markup=kb.back_button(callback=f'get_task_{task_id}')
    )
    await callback.answer()
    await state.set_state(EditorStates.supply)

@user_callback_router.message(EditorStates.supply, F.text)
async def supply_state(message: Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    task = await session.get(Task, data['task_id'])
    update = await orm_edit_supply(session=session, task_id=task.task_id, setting=data['setting'], amount=message.text)
    text = await Texts.supply_editor(session=session, task_id=task.task_id, update=update)
    await message.bot.delete_message(chat_id=message.chat.id, message_id=message.message_id)

    if update == 'success':
        text = await Texts.task_editor(session=session, task_id=task.task_id)
        keyboard = await kb.task_editor(session=session, task_id=task.task_id)
        await message.bot.edit_message_text(chat_id=message.chat.id, message_id=data['mes_id'], text=text, 
                                            reply_markup=keyboard, parse_mode="HTML")
        await state.clear()
    else:
        await message.bot.edit_message_text(chat_id=message.chat.id, message_id=data['mes_id'], text=text, 
                                            reply_markup=kb.back_button(callback=f'get_task_{task.task_id}'))


@user_callback_router.callback_query(F.data.startswith('edit_deposit_'))
async def edit_deposit(callback: CallbackQuery, state:FSMContext, session: AsyncSession):
    task_id = int(callback.data.split('_')[-1])
    task = await session.get(Task, task_id)
    user = await session.get(User, task.user_id)
    await state.update_data(task_id=task_id, mes_id=callback.message.message_id)
    await callback.message.edit_text(
        text=f"Set the budget for this task\nAvailable balance: {user.balance}",
        reply_markup=kb.back_button(callback=f'get_task_{task_id}')
    )
    await callback.answer()
    await state.set_state(EditorStates.deposit)

@user_callback_router.message(EditorStates.deposit, F.text)
async def deposit_state(message: Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    task = await session.get(Task, data['task_id'])
    update = await orm_update_deposit(session=session, task_id=task.task_id, amount=message.text)
    text = await Texts.deposit_editor(session=session, task_id=task.task_id, update=update)
    await message.bot.delete_message(chat_id=message.chat.id, message_id=message.message_id)

    if update == 'success':
        text = await Texts.task_editor(session=session, task_id=task.task_id)
        keyboard = await kb.task_editor(session=session, task_id=task.task_id)
        await message.bot.edit_message_text(chat_id=message.chat.id, message_id=data['mes_id'], text=text, 
                                            reply_markup=keyboard, parse_mode="HTML")
        await state.clear()
    else:
        await message.bot.edit_message_text(chat_id=message.chat.id, message_id=data['mes_id'],
                                            text=text, reply_markup=kb.back_button(callback=f'get_task_{task.task_id}'))


@user_callback_router.callback_query(F.data.startswith('set_recipient_'))
async def set_recipient(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    task_id = int(callback.data.split('_')[-1])
    await orm_update_recipient(session=session, task_id=task_id)
    text = await Texts.task_editor(session=session, task_id=task_id)
    keyboard = await kb.task_editor(session=session, task_id=task_id)
    await callback.message.edit_text(text=text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@user_callback_router.callback_query(F.data.startswith('autobuy_on_'))
async def autobuy_on(callback: CallbackQuery, session: AsyncSession, task_manager: TaskManager):
    task_id = int(callback.data.split('_')[-1])
    task = await session.get(Task, task_id)
    if task.deposit < 100:
        return await callback.answer("First, make a deposit\n(min. 100⭐️)", show_alert=True)
    await orm_autobuy_on(task_id=task_id, task_manager=task_manager, session=session)
    text = await Texts.task_editor(session=session, task_id=task_id)
    keyboard = await kb.task_editor(session=session, task_id=task_id)
    await callback.message.edit_text(text=text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer() 

@user_callback_router.callback_query(F.data.startswith('autobuy_off_'))
async def autobuy_off(callback: CallbackQuery, session: AsyncSession, task_manager: TaskManager):
    task_id = int(callback.data.split('_')[-1])
    await orm_autobuy_off(task_id=task_id, task_manager=task_manager, session=session)
    text = await Texts.task_editor(session=session, task_id=task_id)
    keyboard = await kb.task_editor(session=session, task_id=task_id)
    await callback.message.edit_text(text=text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@user_callback_router.callback_query(F.data == 'help')
async def help(callback: CallbackQuery):
    text = Texts.help()
    keyboard = kb.help()
    await callback.message.edit_text(text=text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

class Support(StatesGroup):
    waiting_text = State()

@user_callback_router.callback_query(F.data == 'support')
async def support(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    last_ticket = await session.scalar(
        select(SupportTicket.created_at)
        .where(SupportTicket.user_id == callback.from_user.id)
        .order_by(SupportTicket.created_at.desc())
    )
    
    if last_ticket:
        last_ticket_naive = last_ticket.replace(tzinfo=None) if last_ticket.tzinfo else last_ticket
        now_naive = datetime.now().replace(tzinfo=None)
        time_diff = now_naive - last_ticket_naive
        if time_diff < timedelta(minutes=60):
            return await callback.answer(f"⏳ Try again later",show_alert=True)

    text = Texts.support()
    keyboard = kb.back_button(callback='help')
    await callback.message.edit_text(text=text, reply_markup=keyboard, parse_mode="HTML")
    await state.update_data(mes_id=callback.message.message_id)
    await state.set_state(Support.waiting_text)
    await callback.answer()

@user_callback_router.message(Support.waiting_text, F.content_type.in_({ContentType.TEXT, ContentType.PHOTO}))
async def support_state(message: Message, session: AsyncSession, state: FSMContext):

    ticket = await orm_create_ticket(session=session, message=message)
    data = await state.get_data()
    if ticket.photo_file_id:
        admin_msg = await message.bot.send_photo(
            chat_id=ADMIN_GROUP_ID,
            photo=ticket.photo_file_id,
            caption=f"🔘 Тикет #{ticket.id}\n"
                   f"👤 Пользователь: {message.from_user.id}\n\n"
                   f"📄 Текст:\n{message.caption}",
            reply_markup=kb.admin_support(ticket.id)
        )
    else:
        admin_msg = await message.bot.send_message(
            chat_id=ADMIN_GROUP_ID,
            text=f"🔘 Тикет #{ticket.id}\n"
                   f"👤 Пользователь: {message.from_user.id}\n\n"
                   f"📄 Текст:\n{message.text}",
            reply_markup=kb.admin_support(ticket.id)
        )
    
    ticket.admin_msg_id = admin_msg.message_id
    await session.commit()
    await message.delete()
    await message.answer("✅ Support ticket submitted!", reply_markup=kb.delete_button())
    text = Texts.main_menu()
    keyboard = await kb.main_menu(session=session, user_id=ticket.user_id)
    await message.bot.edit_message_text(chat_id=message.chat.id, message_id=data['mes_id'],
                                        text=text, reply_markup=keyboard, parse_mode="HTML")
    await state.clear()

@user_callback_router.callback_query(F.data == 'delete_message')
async def delete_message(callback: CallbackQuery):
    await callback.message.delete()
    await callback.answer()

@user_callback_router.message(F.text)
async def plug(message: Message):
    await message.bot.delete_message(chat_id=message.chat.id, message_id=message.message_id)
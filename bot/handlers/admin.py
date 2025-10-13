import os
from aiogram.filters import CommandStart, Command, CommandObject, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message,LabeledPrice, PreCheckoutQuery, CallbackQuery
from aiogram import Router, F
from aiogram.fsm.state import StatesGroup,State
from sqlalchemy.ext.asyncio import AsyncSession

from database.orm_query import *
from bot.filters import ChatTypeFilter, IsAdmin, IsBlocked
import bot.keyboards as kb
from bot.menu_texts import Texts
from dotenv import load_dotenv

load_dotenv()

ADMIN_GROUP_ID = os.getenv("ADMIN_GROUP_ID")

admin_router=Router()
admin_router.message.filter(ChatTypeFilter(['private', 'group']),IsAdmin())
admin_router.callback_query.filter(ChatTypeFilter(['private', 'group']),IsAdmin())

@admin_router.message(Command('refund'))
async def cmd_refund(message: Message,command:CommandObject):
    if not command.args:
        return await message.answer("Укажите ID:\n/refund Abc")
    transaction_id = command.args
    await message.bot.refund_star_payment(user_id=message.from_user.id,telegram_payment_charge_id=transaction_id)

@admin_router.message(Command('admin'))
async def admin(message: Message):
    text = Texts.admin_menu()
    keyboard = kb.admin_menu()
    await message.answer(text=text, reply_markup=keyboard, parse_mode="HTML")

@admin_router.callback_query(F.data == 'admin_menu')
async def admin_menu(callback: CallbackQuery):
    text = Texts.admin_menu()
    keyboard = kb.admin_menu()
    await callback.message.edit_text(text=text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@admin_router.callback_query(F.data == 'balance')
async def balance(callback: CallbackQuery, session: AsyncSession):
    text = Texts.balance()
    keyboard = kb.back_button(callback="admin_menu")
    await callback.message.edit_text(text=text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@admin_router.callback_query(F.data == 'admin_admins')
async def admin_list(callback: CallbackQuery, session: AsyncSession):
    text = await Texts.admin_admins(session=session)
    keyboard = kb.back_button(callback='admin_menu')
    await callback.message.edit_text(text=text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

# @admin_router.callback_query(F.data == 'admin_users')
# async def admin_list(callback: CallbackQuery, session: AsyncSession):
#     text = await Texts.admin_users(session=session)
#     keyboard = kb. 
#     await callback.message.edit_text(text=text, reply_markup=keyboard, parse_mode="HTML")
#     await callback.answer()

@admin_router.message(F.reply_to_message, ChatTypeFilter(["group"]))
async def support_reply(message: Message, session: AsyncSession):
    replied_msg = message.reply_to_message
    
    source_text = replied_msg.caption or replied_msg.text
    ticket_id = int(source_text.split("#")[1].split("\n")[0])
    
    ticket = await session.get(SupportTicket, ticket_id)
    if not ticket:
        return await message.reply("❌ Тикет не найден")
    
    ticket.admin_rpl_id = message.message_id
    await session.commit()
    
    text = Texts.support_answer(source_text, message.text)
        
    await message.bot.send_message(
        chat_id=ticket.user_id,
        text=text,
        reply_markup=kb.delete_button(),
        parse_mode="HTML"
    )
    if replied_msg.photo:
        await message.bot.edit_message_caption(chat_id=message.chat.id, message_id=ticket.admin_msg_id,
                                               caption='✅'+ replied_msg.caption[1:],
                                               reply_markup=kb.admin_support(ticket.id))
    else:
        await message.bot.edit_message_text(chat_id=message.chat.id, message_id=ticket.admin_msg_id,
                                            text='✅' + replied_msg.text[1:],
                                            reply_markup=kb.admin_support(ticket.id))

@admin_router.callback_query(F.data.startswith('delete_ticket_'))
async def delete_ticket(callback: CallbackQuery, session: AsyncSession):
    ticket_id = int(callback.data.split('_')[-1])
    ticket = await session.get(SupportTicket, ticket_id)
    if ticket.admin_rpl_id:
        await callback.bot.delete_message(chat_id=ADMIN_GROUP_ID, message_id=ticket.admin_rpl_id)
    await callback.bot.delete_message(chat_id=ADMIN_GROUP_ID, message_id=ticket.admin_msg_id)
    await orm_delete_ticket(session=session, ticket_id=ticket_id)
    await callback.answer("Тикет удален из базы данных")
    



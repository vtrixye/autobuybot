from aiogram.filters import CommandStart, Command, CommandObject, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, LabeledPrice, PreCheckoutQuery, CallbackQuery
from aiogram import Router, F
from aiogram.fsm.state import StatesGroup, State
from sqlalchemy.ext.asyncio import AsyncSession

from database.orm_query import *
from bot.filters import ChatTypeFilter, IsAdmin, IsBlocked
import bot.keyboards as kb
from bot.menu_texts import Texts
import math

payments_router = Router()
payments_router.message.filter(ChatTypeFilter(["private"]), IsBlocked())
payments_router.callback_query.filter(ChatTypeFilter(["private"]), IsBlocked())


class Payment(StatesGroup):
    amount = State()


@payments_router.callback_query(F.data == "payment")
async def payment_menu(callback: CallbackQuery, state: FSMContext):
    await state.update_data(mes_id=callback.message.message_id)
    await callback.message.edit_text(
        text="Enter deposit amount", reply_markup=kb.back_button(callback="main_menu")
    )
    await callback.answer()
    await state.set_state(Payment.amount)


@payments_router.message(Payment.amount, F.text)
async def cmd_start(message: Message, state: FSMContext):
    data = await state.get_data()
    await message.bot.delete_message(
        chat_id=message.chat.id, message_id=message.message_id
    )
    try:
        amount = math.ceil(int(message.text) * 1.05)
        if 100 <= int(amount * 100 / 105) <= 100000:
            price = [LabeledPrice(label="XTR", amount=amount)]
            invoice_link = await message.bot.create_invoice_link(
                title="Balance top-up",
                description="Top Up Your Balance for Auto-Purchases",
                payload="UNIQUE_PAYLOAD",
                currency="XTR",
                prices=price,
            )
            text = "Complete payment using the link (includes 5% service fee)"
            keyboard = kb.payment(amount, invoice_link)
            await message.bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=data["mes_id"],
                text=text,
                reply_markup=keyboard,
            )
            return
        else:
            text = "Input a value between 100 and 100.000"
    except ValueError:
        text = "Please enter a valid amount (numbers only)"

    keyboard = kb.back_button("main_menu")
    await message.bot.edit_message_text(
        chat_id=message.chat.id,
        message_id=data["mes_id"],
        text=text,
        reply_markup=keyboard,
    )


@payments_router.pre_checkout_query()
async def pre_checkout(pre_checkout_query: PreCheckoutQuery):
    await pre_checkout_query.answer(ok=True)


@payments_router.message(F.successful_payment)
async def successful_payment(
    message: Message, session: AsyncSession, state: FSMContext
):
    user = await session.get(User, message.from_user.id)
    data = await state.get_data()
    result = await orm_payment(
        session=session,
        user_id=user.user_id,
        amount=message.successful_payment.total_amount,
    )
    text = Texts.payment_result(result=result, balance=user.balance)
    await message.bot.delete_message(chat_id=message.chat.id, message_id=data["mes_id"])
    await message.answer(
        text=text, reply_markup=kb.back_button("main_menu"), parse_mode="HTML"
    )
    await state.clear()

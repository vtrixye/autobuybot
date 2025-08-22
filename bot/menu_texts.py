from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from database.models import User, Task
from typing import List
from logger import get_logger

logger = get_logger(__name__)

class Texts:
    # ========== Синхронные методы (без БД) ==========
    @staticmethod
    def main_menu() -> str:
        return """<b>Main Menu</b>

Welcome to the AutoBuy bot!"""

    @staticmethod
    def admin_menu() -> str:
        return "<b>Admin Panel</b>"

    @staticmethod
    def help() -> str:
        return "<b>🆘 Help Center</b>"


    @staticmethod
    def support() -> str:
        return """💬 <b>Contact Support</b>

Please describe your issue in ONE message (attach photo if needed)"""

    @staticmethod
    def support_answer(question: str, reply: str) -> str:
        question_text = question.split('📄 Текст:\n')[1]
        return f"""❔ <b>Your question:</b>
<i>{question_text}</i>

📩 <b>Support reply:</b>
<i>{reply}</i>

(Clicking OK will delete this message)"""

    @staticmethod
    def task_menu() -> str:
        return """<b>Task Management</b>

Create up to 3 auto-buy tasks with custom settings"""

    @staticmethod
    def payment_result(balance: int) -> str:
        return f"""<b>Top-up complete!</b>
New balance: {balance}⭐"""

    @staticmethod
    def balance() -> str:
        return """<b>Balance Management</b>

Format: [ID] [+/-/set]amount
Examples:
<code>123456789 +100</code> - Add 100
<code>123456789 -50</code> - Subtract 50
<code>123456789 200</code> - Set to 200"""

    # ========== Асинхронные методы (с БД) ==========
    @classmethod
    async def profile_menu(cls, session: AsyncSession, user_id: int) -> str:
        user = await session.get(User, user_id)
        if not user:
            return "❌ Profile not found"
            
        deposit_sum = await session.scalar(
            select(func.coalesce(func.sum(Task.deposit), 0))
            .where(Task.user_id == user_id)
        )
        
        return f"""👤 <b>User Profile</b>

ID: {user.user_id}
Balance: {user.balance}⭐
Total deposits: {deposit_sum}⭐"""
    
    @classmethod
    async def task_editor(cls, session: AsyncSession, task_id: int) -> str:
        task = await session.get(Task, task_id)
        if not task:
            return "❌ Task not found"
        
        recipient = task.recipient or 'this account'
        status = "🟢 ON" if task.autobuy_state else "🔴 OFF"
        
        return f"""<b>Task Settings</b>

Status: {status}
Deposit: {task.deposit}⭐
Price range: {task.min_price}-{task.max_price}
Supply range: {task.min_supply}-{task.max_supply}
Recipient: {recipient}"""

    @classmethod
    async def deposit_editor(cls, session: AsyncSession, task_id: int, update: str) -> str:
        task = await session.get(Task, task_id)
        if not task:
            return 'Error'
        
        error_messages = {
            'range_error': 'Input a value between 0 and 9.999.999',
            'value_error': 'Input an integer',
            'balance': 'Not enough balance'
        }
        return error_messages.get(update, 'Error')

    @classmethod
    async def price_editor(cls, session: AsyncSession, task_id: int, update: str) -> str:
        task = await session.get(Task, task_id)
        if not task:
            return ''
        
        error_messages = {
            'max_error': f'Max price must be higher than min price ({task.min_price})',
            'min_error': f'Min price must be lower than max price ({task.max_price})',
            'range_error': 'Input a value between 0 and 1.000.000',
            'value_error': 'Input an integer'
        }
        return error_messages.get(update, '')

    @classmethod
    async def supply_editor(cls, session: AsyncSession, task_id: int, update: str) -> str:
        task = await session.get(Task, task_id)
        if not task:
            return ''
        
        error_messages = {
            'max_error': f'Max supply must exceed min supply ({task.min_supply})',
            'min_error': f'Min supply must be below max supply ({task.max_supply})',
            'range_error': 'Input a value between 0 and 9.999.999',
            'value_error': 'Input an integer'
        }
        return error_messages.get(update, '')
    
    @classmethod
    async def admin_admins(cls, session: AsyncSession) -> str:
        admins = await session.scalars(
            select(User)
            .where(User.admin == True)
            .order_by(User.user_id)
        )
        
        admin_list = [
            f"- {admin.name} @{admin.username or 'N/A'} | ID: <code>{admin.user_id}</code>"
            for admin in admins
        ]
        
        return """<b>Admin List</b>\n\n""" + "\n".join(admin_list)
    

    # async def history(session: AsyncSession, user_id: int) -> str:
    #     user = await session.get(User, user_id)
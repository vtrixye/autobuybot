from .commands import user_commands_router
from .payments import payments_router
from .admin import admin_router
from .callback import user_callback_router

routers = [
    payments_router,
    user_commands_router,
    admin_router,
    user_callback_router
]

__all__ = ['routers']
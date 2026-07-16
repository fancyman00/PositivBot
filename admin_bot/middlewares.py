from aiogram import BaseMiddleware
from aiogram.types import Update
from config import settings

class AdminMiddleware(BaseMiddleware):
    async def __call__(self, handler, event: Update, data):
        if event.message and event.message.chat.id != settings.BOT.CHANNEL_ID:
            await event.message.answer("❌ Доступ запрещен")
            return
        return await handler(event, data)
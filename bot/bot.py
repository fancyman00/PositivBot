from aiogram import Bot
from    task_manager import BackgroundTaskManager
from config import settings

bot = Bot(token=settings.BOT.TOKEN)
background_task_manager = BackgroundTaskManager()

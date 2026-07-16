import logging
from aiogram import Dispatcher, types
from broker import init_broadcast_system
from bot import bot
from middlewares import AdminMiddleware
from handlers import admin_router
import asyncio

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def check_admin_startup_settings():
    """Проверка настроек при запуске админ бота"""
    try:
        from shared.settings_manager import settings_manager
        
        # Проверяем прокси
        proxy = await settings_manager.get_proxy()
        if not proxy or not proxy.strip():
            logger.warning("Прокси не настроен при запуске админ бота")
        
        # Проверяем ссылку на политику конфиденциальности
        privacy_url = await settings_manager.get_privacy_policy_url()
        if not privacy_url or not privacy_url.strip():
            logger.warning("Ссылка на политику конфиденциальности не настроена при запуске админ бота")
        
        logger.info("Админ бот успешно запущен")
        
    except Exception as e:
        logger.error(f"Ошибка проверки настроек при запуске админ бота: {e}")

async def main():
    dp = Dispatcher()
    dp.update.middleware(AdminMiddleware())
    await bot.set_my_commands([
        types.BotCommand(command="admin", description="Админ-панель")
    ])
    dp.include_router(admin_router)
    
    # Проверяем настройки при запуске
    await check_admin_startup_settings()
    
    async with init_broadcast_system(bot):
        await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

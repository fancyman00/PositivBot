import asyncio
import logging
import os
import glob
from aiogram import Dispatcher
from broker import broadcast_response_command, init_broadcast_system
from bot import bot
from handlers import router
from test import load_test
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def cleanup_temp_files():
    """Очищает все временные файлы при запуске бота"""
    try:
        # Очищаем все файлы в папке tmp
        tmp_patterns = ["tmp/*.mp4", "tmp/*.png", "tmp/*.jpg", "tmp/*.mp3"]
        
        for pattern in tmp_patterns:
            files = glob.glob(pattern)
            for file_path in files:
                try:
                    if os.path.exists(file_path):
                        os.remove(file_path)
                        logger.info(f"Удален временный файл при запуске: {file_path}")
                except Exception as e:
                    logger.warning(f"Не удалось удалить файл {file_path}: {e}")
                    
        logger.info("Очистка временных файлов при запуске завершена")
    except Exception as e:
        logger.error(f"Ошибка при очистке временных файлов при запуске: {e}")


async def main():
    dp = Dispatcher()
    dp.include_router(router)
    
    # Очищаем временные файлы при запуске
    await cleanup_temp_files()
    
    # Инициализируем настройки ElevenLabs (включая проверку прокси)
    from video.voice import main_setup
    await main_setup()
    
    await broadcast_response_command("🟢 Бот успешно запущен")
    async with init_broadcast_system(bot):
        await dp.start_polling(bot)
        # await asyncio.gather(dp.start_polling(bot), load_test(60))
if __name__ == "__main__":
    asyncio.run(main())
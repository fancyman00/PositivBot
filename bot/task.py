import asyncio
import os
import time
import uuid

import aiofiles
from loguru import logger
from bot import bot
from video.final import generate
from shared.companies.crud import get_company_by_name
from shared.users.crud import get_user_by_id, set_received
from bot import background_task_manager
from aiogram.types import BufferedInputFile
from broker import broadcast_response_command
async def video_task(company_name: str, telegram_id: str, id: int):
    start_time = time.time()
    video_filepath = f"tmp/{uuid.uuid4()}.mp4"
    generated_successfully = False  # Флаг успешной генерации
    
    try:        
        background_task_manager.create_task(str(telegram_id), 0)

        company, user = await asyncio.gather(
            get_company_by_name(company_name), 
            get_user_by_id(id)
        )
        
        # Проверяем данные пользователя
        if not user or not user.child_name or not user.child_age:
            raise ValueError(f"Неполные данные пользователя: {user}")

        logger.info(f"Начинаем генерацию видео для пользователя {telegram_id}: {user.child_name}, {user.child_age}")

        # Генерируем видео
        await generate(
            name=user.child_name,
            age=user.child_age,
            ach=user.child_ach,
            video_filepath=video_filepath,
            child_filepath=user.image_path,
            logo_filepath=company.image_path,
        )
        generated_successfully = True

        # Проверяем существование файла перед отправкой
        if await asyncio.to_thread(os.path.exists, video_filepath):
            async with aiofiles.open(video_filepath, "rb") as f:
                video_data = await f.read()
                if len(video_data) == 0:
                    raise ValueError("Generated video file is empty")
                
                await bot.send_video(
                    chat_id=str(telegram_id),
                    video=BufferedInputFile(video_data, filename="video.mp4"),
                    width=1432,
                    height=1080,
                    request_timeout=1200,
                )
            await set_received(user.id)
            logger.info(f"Видео успешно отправлено пользователю {telegram_id}")
        else:
            raise FileNotFoundError(f"Video file {video_filepath} was not created")

    except Exception as e:
        await broadcast_response_command(f"Ошибка при генерации видео: {str(e)}")
        logger.error(f"Ошибка при генерации видео для пользователя {telegram_id}: {str(e)}")
        await bot.send_message(
            chat_id=telegram_id,
            text="⚠️ Произошла ошибка при генерации видео. Пожалуйста, попробуйте позже."
        )
        
    finally:
        logger.info(f"Processing time: {time.time() - start_time:.2f}s")
        background_task_manager.remove_task(str(telegram_id))
        
        # Удаляем файл только если он был создан
        if generated_successfully:
            try:
                if await asyncio.to_thread(os.path.exists, video_filepath):
                    await asyncio.to_thread(os.remove, video_filepath)
                    logger.info(f"Удален временный видеофайл: {video_filepath}")
            except Exception as e:
                logger.warning(f"Error removing temp file: {e}")
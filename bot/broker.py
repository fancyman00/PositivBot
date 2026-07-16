import asyncio
from contextlib import asynccontextmanager
import json
from typing import List
import redis.asyncio as aioredis
from redis.asyncio import Redis
from loguru import logger
from shared.users.crud import get_unique_users
from shared.users.models import User
from aiogram import Bot
from config import settings

async def broadcast_response_command(text: str):
    try:
        async with aioredis.from_url(
            f"redis://{settings.REDIS.USER}:{settings.REDIS.PASS}"
            f"@{settings.REDIS.HOST}:{settings.REDIS.PORT}/13"
        ) as pub_redis:
            task = {"text": text, "from": "bot"}
            await pub_redis.publish('broadcast_channel', json.dumps(task))
    except Exception as e:
        logger.error(f"Broadcast error: {e}")

async def process_broadcast(bot: Bot):
    sub_redis: Redis = aioredis.from_url(
        f"redis://{settings.REDIS.HOST}:{settings.REDIS.PORT}/12",
        username=settings.REDIS.USER,
        password=settings.REDIS.PASS
    )
    pubsub = sub_redis.pubsub()
    await pubsub.subscribe('broadcast_channel')
    logger.info(f"broadcast_channel sub")

    async for message in pubsub.listen():
        if message['type'] == 'message':
            try:
                data = json.loads(message['data'].decode())
                if 'from' in data and data['from'] == 'adm':
                    users: List[User] = await get_unique_users()
                    success = 0
                    failed = 0
                    
                    for user in users:
                        try:
                            await bot.send_message(str(user.telegram_id), text=data['text'])
                            success += 1
                        except Exception as e:
                            logger.error(f"Ошибка при отправке сообщения: {str(e)}")
                            failed += 1
                    
                    result_text = (
                        f"📤 Результаты рассылки:\n"
                        f"• Успешно: {success}\n"
                        f"• Не удалось: {failed}"
                    )
                    await broadcast_response_command(result_text)
            except Exception as e:
                logger.info(f"Ошибка обработки: {e}")
    await pubsub.unsubscribe()
    await sub_redis.close()

@asynccontextmanager
async def init_broadcast_system(bot: Bot):
    task = asyncio.create_task(process_broadcast(bot))
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        logger.info("Broadcast system stopped")
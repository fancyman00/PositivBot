import asyncio
from contextlib import asynccontextmanager
import json
from aiogram.types import Message
import redis.asyncio as aioredis
from redis.asyncio import Redis
from loguru import logger
from aiogram import Bot
from config import settings

async def broadcast_command(message: Message):    
    try:
        async with Redis.from_url(
            f"redis://{settings.REDIS.USER}:{settings.REDIS.PASS}"
            f"@{settings.REDIS.HOST}:{settings.REDIS.PORT}/12"
        ) as redis:
            task = {"text": message.text, "from": "adm"}
            await redis.publish('broadcast_channel', json.dumps(task))
            await message.answer("Команда отправлена на обработку!")
    except Exception as e:
        logger.error(f"Broadcast error: {e}")
        await message.answer("Ошибка отправки команды")

async def process_broadcast(bot: Bot):
    sub_redis: Redis = aioredis.from_url(
        f"redis://{settings.REDIS.HOST}:{settings.REDIS.PORT}/13",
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
                if 'from' in data and data['from'] == 'bot':
                    await bot.send_message(
                        chat_id=settings.BOT.CHANNEL_ID,
                        text=data['text'],
                        parse_mode="HTML"
                    )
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
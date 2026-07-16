import asyncio
import time
from contextlib import asynccontextmanager
from anyio import fail_after, move_on_after
from elevenlabs import VoiceSettings
from elevenlabs.client import AsyncElevenLabs
import httpx
from loguru import logger
import aiofiles
from config import settings
from shared.settings_manager import settings_manager
from tools import age_to_words
import uuid
from typing import Optional
from broker import broadcast_response_command

# Конфигурация
DED_MOROZ_VOICE_ID = "bGMUqbtD9XfezCGMKnLE"
MAX_PARALLEL_REQUESTS = 10  # Соответствует лимиту подписки
REQUEST_TIMEOUT = 25
CHUNK_TIMEOUT = 2
RETRY_ATTEMPTS = 3
RETRY_DELAY = 1.5

class ElevenLabsAPIManager:
    def __init__(self):
        self.semaphore = asyncio.Semaphore(MAX_PARALLEL_REQUESTS)
        self.client: Optional[AsyncElevenLabs] = None
        self.httpx_client: Optional[httpx.AsyncClient] = None

    async def setup(self):
        # Получаем прокси из новых настроек
        proxy = await settings_manager.get_working_proxy()
        
        # Создаем httpx клиент с прокси только если он не пустой
        if proxy and proxy.strip():
            self.httpx_client = httpx.AsyncClient(
                proxy=proxy,
                timeout=httpx.Timeout(10.0, read=30.0),
                limits=httpx.Limits(max_connections=MAX_PARALLEL_REQUESTS)
            )
            logger.info(f"ElevenLabs настроен с прокси: {proxy}")
        else:
            self.httpx_client = httpx.AsyncClient(
                timeout=httpx.Timeout(10.0, read=30.0),
                limits=httpx.Limits(max_connections=MAX_PARALLEL_REQUESTS)
            )
            # Отправляем предупреждение в админ канал
            warning_message = (
                "⚠️ <b>Внимание!</b>\n\n"
                "Прокси для ElevenLabs не настроен. "
                "Генерация голоса будет работать без прокси, "
                "что может привести к ограничениям или блокировкам.\n\n"
                "Рекомендуется настроить прокси через админ панель."
            )
            try:
                await broadcast_response_command(warning_message)
                logger.warning("Отправлено предупреждение о отсутствии прокси в админ канал")
            except Exception as e:
                logger.error(f"Ошибка отправки предупреждения: {e}")
        
        self.client = AsyncElevenLabs(
            api_key="sk_4d4790641ec7559b191581510c1d2895ffc94b9153a5fbdf",
            httpx_client=self.httpx_client
        )

    async def close(self):
        if self.httpx_client:
            await self.httpx_client.aclose()

    @asynccontextmanager
    async def api_call(self):
        async with self.semaphore:
            try:
                yield
            except Exception as e:
                raise

api_manager = ElevenLabsAPIManager()

async def generate_audio_data(text: str) -> bytes:
    # Убеждаемся, что API менеджер инициализирован
    if not api_manager.client:
        await api_manager.setup()
    
    attempt = 0
    last_error = None
    
    while attempt < RETRY_ATTEMPTS:
        try:
            async with api_manager.api_call():
                audio_stream = api_manager.client.text_to_speech.convert(
                    text=text,
                    voice_id=DED_MOROZ_VOICE_ID,
                    model_id="eleven_multilingual_v2",
                    voice_settings=VoiceSettings(
                        stability=0.5,
                        similarity_boost=0.5,
                        style=0.5,
                        use_speaker_boost=True
                    )
                )

                audio_data = b""
                async for chunk in audio_stream:
                    with move_on_after(CHUNK_TIMEOUT):
                        if chunk:
                            audio_data += chunk
                        else:
                            break
                
                if len(audio_data) < 1024:
                    raise ValueError("Invalid audio data received")
                
                return audio_data

        except Exception as e:
            last_error = e
            await asyncio.sleep(RETRY_DELAY * (2 ** attempt))
            attempt += 1

    raise last_error

async def save_audio_file(data: bytes):
    """Асинхронная запись аудиофайла"""
    filename = f"tmp/{uuid.uuid4()}.mp3"
    try:
        async with aiofiles.open(filename, "wb") as f:
            await f.write(data)
        return filename
    except Exception as e:
        raise

async def generate_ded_moroz_voice(text: str):
    audio_data = None
    try:
        audio_data = await generate_audio_data(text)
        return await save_audio_file(audio_data)
    except Exception as e:
        raise
    
async def generate_voice(age: int, name: str):
    """Генерация персонализированного аудио"""
    try:
        text = f"{name}, тебе уже {age_to_words(age)}"
        return await generate_ded_moroz_voice(text)
    except Exception as e:
        raise

async def main_setup():
    await api_manager.setup()
    
    # Проверяем настройки при запуске
    await check_startup_settings()

# Глобальная переменная для отслеживания отправки уведомления о запуске
_startup_notification_sent = False

async def check_startup_settings():
    """Проверка настроек при запуске бота"""
    global _startup_notification_sent
    
    # Проверяем, было ли уже отправлено уведомление
    if _startup_notification_sent:
        return
    
    try:
        # Проверяем прокси
        proxy = await settings_manager.get_proxy()
        if not proxy or not proxy.strip():
            warning_message = (
                "⚠️ <b>Внимание при запуске!</b>\n\n"
                "Прокси для ElevenLabs не настроен. "
                "Генерация голоса будет работать без прокси, "
                "что может привести к ограничениям или блокировкам.\n\n"
                "Рекомендуется настроить прокси через админ панель."
            )
            await broadcast_response_command(warning_message)
            logger.warning("Отправлено предупреждение о отсутствии прокси при запуске")
            _startup_notification_sent = True
            return
        
        # Проверяем ссылку на политику конфиденциальности
        privacy_url = await settings_manager.get_privacy_policy_url()
        if not privacy_url or not privacy_url.strip():
            warning_message = (
                "⚠️ <b>Внимание при запуске!</b>\n\n"
                "Ссылка на политику конфиденциальности не настроена. "
                "Пользователи не смогут ознакомиться с политикой конфиденциальности.\n\n"
                "Рекомендуется настроить ссылку через админ панель."
            )
            await broadcast_response_command(warning_message)
            logger.warning("Отправлено предупреждение о отсутствии ссылки на политику при запуске")
            _startup_notification_sent = True
            return
        
        # Если все настроено, отправляем уведомление об успешном запуске
        if (proxy and proxy.strip()) and (privacy_url and privacy_url.strip()):
            success_message = (
                "✅ <b>Бот успешно запущен!</b>\n\n"
                "Все настройки проверены:\n"
                "• Прокси настроен ✓\n"
                "• Ссылка на политику конфиденциальности настроена ✓\n\n"
                "Система готова к работе!"
            )
            await broadcast_response_command(success_message)
            logger.info("Отправлено уведомление об успешном запуске")
            _startup_notification_sent = True
            
    except Exception as e:
        error_message = f"❌ <b>Ошибка при проверке настроек:</b> {str(e)}"
        await broadcast_response_command(error_message)
        logger.error(f"Ошибка проверки настроек при запуске: {e}")
        _startup_notification_sent = True

async def main_cleanup():
    await api_manager.close()

# Инициализация будет происходить при первом вызове



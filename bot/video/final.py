import os
import uuid

from loguru import logger
import asyncio
from video.test_ffmpeg import generate_video
from tools import age_to_words
from video.voice import generate_voice
from concurrent.futures import ProcessPoolExecutor
from functools import partial

process_pool = ProcessPoolExecutor(max_workers=os.cpu_count())


async def generate(
    name: str,
    age: int,
    video_filepath,
    ach: str = None,
    logo_filepath: str = None,
    child_filepath: str = None,
):
    # Логируем входные параметры для отладки
    logger.info(f"Генерация видео для: имя={name}, возраст={age}, достижения={ach}")
    logger.info(f"Пути файлов: video={video_filepath}, logo={logo_filepath}, child={child_filepath}")
    
    # Проверяем, что входные параметры не пустые
    if not name or not name.strip():
        raise ValueError("Имя не может быть пустым")
    if not age or age <= 0:
        raise ValueError("Возраст должен быть положительным числом")
    
    text1 = name.strip().title()
    text1 = name.strip().replace(" ", "\n")
    age_text = age_to_words(age)
    if ach:
        parts = ach.split(",")
        formatted = []

        for part in parts:
            stripped = part.strip()
            if stripped:
                capitalized = "• " + stripped[0].upper() + stripped[1:]
                formatted.append(capitalized)

        text2 = "\n\n".join(formatted)

        text1 += f"\n{"-"*len(name)*2}\n{age_text}"
    else:
        text2 = age_text

    audio3 = None

    try:
        audio1 = "assets/1.mp3"
        audio2 = "assets/2.mp3"
        audio4 = "assets/3.mp3"
        audio3 = await generate_voice(age=age, name=name)
        if audio3:
            video_task = partial(
                generate_video,
                video_path=video_filepath,
                text1=text1,
                text2=text2,
                audio_tracks=[audio1, audio2, audio3, audio4],
                logo_path=logo_filepath,
                child_path=child_filepath,
            )

            # Запускаем в пуле процессов
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(process_pool, video_task)

            # Проверяем, не вернулось ли исключение
            if isinstance(result, Exception):
                raise result
        
        else:
            raise Exception("Не удалось сгенерировать аудиофайл")
    except Exception as e:
        logger.error(f"Ошибка в generate: {str(e)}")
        raise  # Пробрасываем исключение дальше после логирования

    finally:
        # Безопасное удаление временного файла
        if audio3 and os.path.exists(audio3):
            try:
                os.remove(audio3)
                logger.info(f"Удален временный аудиофайл: {audio3}")
            except Exception as e:
                logger.warning(f"Ошибка при удалении {audio3}: {str(e)}")
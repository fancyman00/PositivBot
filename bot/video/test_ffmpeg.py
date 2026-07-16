import math
import os
import subprocess
import uuid
from PIL import Image, ImageDraw, ImageFont
from loguru import logger
import numpy as np
import json

max_child_image_width = 670
max_child_image_height = 517
max_logo_image_width = 300


def get_audio_duration(audio_path):
    """Получает длительность аудиофайла в секундах"""
    try:
        cmd = [
            "ffprobe",
            "-v", "quiet",
            "-show_entries", "format=duration",
            "-of", "json",
            audio_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        return float(data['format']['duration'])
    except Exception as e:
        logger.error(f"Ошибка получения длительности аудио {audio_path}: {e}")
        return 0.0


def calculate_font_size(text, font_path, max_width, max_height):
    """Автоматический подбор размера шрифта под заданную область"""
    min_font_size = 8
    max_font_size = 72
    best_size = min_font_size

    while min_font_size <= max_font_size:
        current_size = (min_font_size + max_font_size) // 2
        font = ImageFont.truetype(font_path, current_size)

        temp_img = Image.new("RGB", (1, 1))
        draw = ImageDraw.Draw(temp_img)
        bbox = draw.textbbox((0, 0), text, font=font, anchor="mm")
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        if text_width <= max_width and text_height <= max_height:
            best_size = current_size
            min_font_size = current_size + 1
        else:
            max_font_size = current_size - 1

    return best_size


def create_text_image(
    text,
    font_path,
    output_path,
    rotation=0,
    color=(0, 0, 0, 175),
    max_width=400,
    max_height=700,
):
    """Создаёт изображение текста с поворотом"""
    font_size = calculate_font_size(text, font_path, max_width, max_height)
    font = ImageFont.truetype(font_path, font_size)
    temp_draw = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    text_bbox = temp_draw.textbbox((0, 0), text, font=font, anchor="mm")
    text_width = text_bbox[2] - text_bbox[0]
    text_height = text_bbox[3] - text_bbox[1]

    # Увеличиваем паддинг для лучшего качества и предотвращения обрезания при повороте
    padding = 60  # Увеличиваем с 20 до 60 для лучшего качества
    img = Image.new("RGBA", (int(text_width + padding), int(text_height + padding)), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Рисуем текст с улучшенным позиционированием
    draw.text(
        (img.width // 2, img.height // 2),
        text,
        font=font,
        fill=color,
        anchor="mm",
        align="center",
    )
    
    # Применяем поворот с улучшенными параметрами для лучшего качества
    if rotation != 0:
        # Используем BICUBIC для лучшего качества при повороте
        # Добавляем дополнительный паддинг для предотвращения обрезания
        expanded_img = Image.new("RGBA", (img.width + 40, img.height + 40), (0, 0, 0, 0))
        expanded_img.paste(img, (20, 20))
        
        rotated_img = expanded_img.rotate(
            rotation, 
            expand=True, 
            resample=Image.BICUBIC, 
            fillcolor=(0, 0, 0, 0)
        )
        img = rotated_img
    
    # Сохраняем с высоким качеством
    img.save(output_path, "PNG", optimize=False)


def create_rotated_image(
    image_path: str,
    output_path,
    rotation=0,
    bg_padding=100,
    max_height=700,
    border_image_path="assets/frame.png",
):
    try:
        image = Image.open(image_path).convert("RGBA")
    except Exception as e:
        print(f"Ошибка открытия изображения: {e}")
        return np.zeros((1, 1, 4), dtype=np.uint8)

    orig_width, orig_height = image.size

    # Размер фона (изображение + паддинг)
    padded_width = orig_width + 2 * bg_padding
    padded_height = orig_height + 2 * bg_padding

    # Создаем фон для основного изображения
    bg_image = Image.new("RGBA", (padded_width, padded_height), (0, 0, 0, 0))

    # Добавляем рамку (+30px к размеру фона)
    if border_image_path:
        try:
            border_img = Image.open(border_image_path).convert("RGBA")

            # Размер рамки: фон +30px по каждому измерению
            if orig_width > orig_height:
                border_width_total = padded_width + 660
                border_height_total = padded_height + 60
            else:
                border_width_total = padded_width + 400
                border_height_total = padded_height + 200
            # Масштабируем рамку
            border_img = border_img.resize((border_width_total, border_height_total))

            # Создаем отдельный слой для рамки
            border_layer = Image.new(
                "RGBA", (padded_width, padded_height), (0, 0, 0, 0)
            )

            # Центрируем увеличенную рамку
            if orig_width > orig_height:
                border_layer.paste(
                    border_img,
                    (-345, -40),  # Смещение для компенсации размера
                    border_img,
                )
            else:
                border_layer.paste(
                    border_img,
                    (-200, -100),  # Смещение для компенсации размера
                    border_img,
                )
            # Композиция: сначала рамка, потом фон
            bg_image = Image.alpha_composite(border_layer, bg_image)

        except Exception as e:
            print(f"Ошибка загрузки рамки: {e}")

    # Вставляем основное изображение
    bg_image.paste(image, (bg_padding, bg_padding), image)

    # Поворот и масштабирование
    rotated_img = bg_image.rotate(
        rotation, expand=True, resample=Image.BICUBIC, fillcolor=(0, 0, 0, 0)
    )

    if rotated_img.height > max_height:
        scale = max_height / rotated_img.height
        rotated_img = rotated_img.resize(
            (int(rotated_img.width * scale), max_height), resample=Image.BICUBIC
        )

    rotated_img.save(output_path)


def generate_video(
    video_path: str,
    logo_path: str = None,
    child_path: str = None,
    text1=None,
    text2=None,
    audio_tracks=None,
    font_path="assets/font.ttf",
    input_path: str = "assets/main.mp4",
    insert_image_path: str = None,  # Новый параметр для картинки вставки
):
    """Генерация видео с помощью ffmpeg и subprocess."""
    temp_files = []

    # Проверка обязательных файлов
    for path, name in [(input_path, "Основное видео"), (font_path, "Шрифт")]:
        if not os.path.exists(path):
            logger.error(f"Файл {name} не найден: {path}")
            raise FileNotFoundError(f"{path} не существует")

    # Проверка опциональных файлов
    for path, name in [(logo_path, "Логотип"), (child_path, "Детское изображение"), (insert_image_path, "Вставляемое изображение")]:
        if path and not os.path.exists(path):
            logger.error(f"Файл {name} не найден: {path}")
            raise FileNotFoundError(f"{path} не существует")

    # Проверка аудио треков
    if audio_tracks:
        for track in audio_tracks:
            if not os.path.exists(track):
                logger.error(f"Аудио трек не найден: {track}")
                raise FileNotFoundError(f"{track} не существует")

    # Обработка audio3 (третий трек в списке)
    audio3_duration = 0.0
    if audio_tracks and len(audio_tracks) >= 3:
        audio3_path = audio_tracks[2]  # audio3 - третий трек
        audio3_duration = get_audio_duration(audio3_path)
        logger.info(f"Длительность audio3: {audio3_duration} секунд")

    audio3_dif_time = -(4 - audio3_duration)  # разница времени

    filters = []
    inputs = ["-i", input_path]
    input_count = 1
    current_video = "[0:v]"
    
    # Обработка вставки паузы        
    if audio3_dif_time > 0:  # Дорожка ДЛИННЕЕ 4 секунд
        delta = audio3_dif_time
        # Зацикливаем кадр на 61 секунде
        video_filters = [
            "[0:v]split=3[mainv1][mainv2][mainv3]",
            f"[mainv1]trim=0:61,setpts=PTS-STARTPTS[part1]",
            f"[mainv2]trim=61:61,setpts=PTS-STARTPTS[snapshot]",
            f"[snapshot]loop=loop=-1:size=1:start=0,trim=0:{delta},setpts=PTS-STARTPTS[part2]",
            f"[mainv3]trim=61,setpts=PTS-STARTPTS+{delta}/TB[part3]",
            "[part1][part2][part3]concat=n=3:v=1:a=0[outv_base]"
        ]
        filters.extend(video_filters)
        current_video = "[outv_base]"
        
    elif audio3_dif_time < 0:
        # Вырезание фрагмента
        start_time = 61 + audio3_dif_time  # Начало вырезания
        
        video_filters = [
            "[0:v]split=2[mainv1][mainv2]",
            f"[mainv1]trim=0:{start_time},setpts=PTS-STARTPTS[part1]",
            f"[mainv2]trim=61,setpts=PTS-STARTPTS[part2]",
            "[part1][part2]concat=n=2:v=1:a=0[outv_base]"
        ]
        filters.extend(video_filters)
        current_video = "[outv_base]"

    text_time_end = 61 + audio3_dif_time + 0.25
    logo_start = 65.2 + audio3_dif_time
    logo_end = 68 + audio3_dif_time
    child_end = 65.25 + audio3_dif_time

    try:
        # Обработка child_path
        if child_path:
            inputs.extend(["-i", child_path])
            scale_filter = (
                f"[{input_count}:v]"
                f"scale="
                f"w='if(gt(iw,ih),{max_child_image_width},-1)':"
                f"h='if(gt(iw,ih),-1,{max_child_image_height})'"
                f"[child]"
            )
            filters.append(scale_filter)
            filters.append(
                f"{current_video}[child]overlay=(W-w)/2+50:(H-h)/2-97:enable='between(t,{text_time_end},{child_end})'[v1]"
            )
            current_video = "[v1]"
            input_count += 1

        # Обработка logo_path
        if logo_path:
            inputs.extend(["-i", logo_path])
            filters.append(
                f"{current_video}[{input_count}:v]overlay=(W-w)/2:(H-h)/2:enable='between(t,{logo_start},{logo_end})'[v2]"
            )
            current_video = "[v2]"
            input_count += 1

        # Генерация текстовых изображений
        def create_and_validate_text_image(text, path, rotation):
            try:
                create_text_image(text, font_path, path, rotation=rotation)
                if not os.path.exists(path):
                    raise RuntimeError(f"Файл не создан: {path}")
            except Exception as e:
                logger.error(f"Ошибка создания текстового изображения {path}: {e}")
                raise

        if text1:
            text1_path = f"tmp/{uuid.uuid4()}.png"
            temp_files.append(text1_path)
            create_and_validate_text_image(text1, text1_path, -5)
            inputs.extend(["-i", text1_path])
            filters.append(f"[{input_count}:v]scale=400:-1[text1]")
            filters.append(
                f"{current_video}[text1]overlay=(W-w)/2-250:(H-h)/2+{200 if child_path else 0}:enable='between(t,52.25,{text_time_end})'[v3]"
            )

            current_video = "[v3]"
            input_count += 1

        if text2:
            text2_path = f"tmp/{uuid.uuid4()}.png"
            temp_files.append(text2_path)
            create_and_validate_text_image(text2, text2_path, 4)
            inputs.extend(["-i", text2_path])
            filters.append(f"[{input_count}:v]scale=400:-1[text2]")
            filters.append(
                f"{current_video}[text2]overlay=(W-w)/2+225:(H-h)/2:enable='between(t,52.25,{text_time_end})'[v4]"
            )
            current_video = "[v4]"
            input_count += 1

        if child_path:
            child_book_path = f"tmp/{uuid.uuid4()}.png"
            temp_files.append(child_book_path)
            try:
                create_rotated_image(child_path, child_book_path, rotation=-5)
                if not os.path.exists(child_book_path):
                    raise RuntimeError(f"Файл не создан: {child_book_path}")
            except Exception as e:
                logger.error(f"Ошибка создания повернутого изображения: {e}")
                raise

            inputs.extend(["-i", child_book_path])
            scale_filter = (
                f"[{input_count}:v]"
                f"scale="
                f"w='if(gt(iw,ih),{450},-1)':"
                f"h='if(gt(iw,ih),-1,{400})'"
                f"[child_book]"
            )
            filters.append(scale_filter)
            filters.append(
                f"{current_video}[child_book]overlay=(W-w)/2-225:(H-h)/2-150:enable='between(t,52.5,{text_time_end})'[v5]"
            )

            current_video = "[v5]"
            input_count += 1

        filters.append(f"{current_video}format=yuv420p[outv]")

        # Обработка аудио (без изменений)
        audio_map = ""
        if audio_tracks:
            audio_inputs = []
            audio_start_idx = input_count
            for track in audio_tracks:
                inputs.extend(["-i", track])
                audio_inputs.append(f"[{audio_start_idx}:a]")
                audio_start_idx += 1

            audio_filter = (
                f"{''.join(audio_inputs)}"
                f"concat=n={len(audio_tracks)}:v=0:a=1[audio]"
            )
            filters.append(audio_filter)
            audio_map = "-map [audio]"
        else:
            audio_map = "-map 0:a?"

        # Убираем пустые строки из фильтров
        filters = [f for f in filters if f.strip()]
        filter_complex = ";".join(filters)
        
        command = [
            "ffmpeg",
            "-loglevel", "error",
            "-y",
            *inputs,
            "-filter_complex",
            filter_complex,
            "-map", "[outv]",
            *audio_map.split(),
            "-c:v", "libx264",
            "-preset", "superfast",
            "-crf", "24",
            "-c:a", "aac",
            "-b:a", "192k",
            "-r", "30",
            "-threads", "0",
            video_path,
        ]

        logger.info(f"Запуск команды FFmpeg: {' '.join(command)}")
        result = subprocess.run(
            command,
            check=True,
            stderr=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )

    except subprocess.CalledProcessError as e:
        logger.error("Ошибка FFmpeg:")
        logger.error(f"Код ошибки: {e.returncode}")
        logger.error(f"Вывод FFmpeg (stderr):\n{e.stderr}")
        raise RuntimeError("Ошибка генерации видео") from e

    except Exception as e:
        logger.error(f"Критическая ошибка: {str(e)}", exc_info=True)
        raise

    finally:
        for file_path in temp_files:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
            except Exception as e:
                logger.error(f"Ошибка удаления {file_path}: {e}")
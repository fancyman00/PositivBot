from PIL import Image, UnidentifiedImageError
from pathlib import Path
import logging
from typing import Optional, Tuple

# Настройка логгера
logging.basicConfig(level=logging.ERROR)
logger = logging.getLogger(__name__)

def overlay_images(
    background_path: str,
    overlay_path: str,
    output_path: str,
    coordinates: Tuple[int, int],
    overlay_size: Optional[Tuple[int, int]] = None,
    quality: int = 95
) -> None:
    """
    Накладывает изображение с прозрачностью на фон с обработкой ошибок
    
    :raises ValueError: При некорректных входных параметрах
    :raises RuntimeError: При ошибках обработки изображений
    """
    try:
        # Валидация входных параметров
        if not Path(background_path).exists():
            raise FileNotFoundError(f"Фоновое изображение не найдено: {background_path}")
        if not Path(overlay_path).exists():
            raise FileNotFoundError(f"Накладываемое изображение не найдено: {overlay_path}")
        if any(coord < 0 for coord in coordinates):
            raise ValueError("Координаты не могут быть отрицательными")
        if overlay_size and any(size <= 0 for size in overlay_size):
            raise ValueError("Размеры изображения должны быть положительными числами")
        if not 1 <= quality <= 100:
            raise ValueError("Качество должно быть в диапазоне 1-100")

        # Проверка формата выходного файла
        output_format = "JPEG" if output_path.lower().endswith((".jpg", ".jpeg")) else "PNG"
        
        with Image.open(background_path) as bg, Image.open(overlay_path) as ov:
            # Конвертация фона
            background = bg.convert("RGBA") if bg.mode != "RGBA" else bg.copy()
            
            # Подготовка оверлея
            try:
                overlay = ov.convert("RGBA")
                if overlay_size:
                    overlay = overlay.resize(
                        overlay_size,
                        resample=Image.Resampling.LANCZOS,
                        reducing_gap=3.0
                    )
            except ValueError as e:
                raise RuntimeError("Ошибка обработки накладываемого изображения") from e

            # Создание композита
            composite = Image.new("RGBA", background.size)
            composite.alpha_composite(background, (0, 0))
            
            try:
                composite.alpha_composite(overlay, coordinates)
            except ValueError as e:
                raise RuntimeError("Некорректные координаты для наложения") from e

            # Конвертация для JPEG
            if output_format == "JPEG":
                composite = composite.convert("RGB")

            # Сохранение результата
            output_dir = Path(output_path).parent
            if not output_dir.exists():
                output_dir.mkdir(parents=True, exist_ok=True)
                
            save_args = {
                "format": output_format,
                "quality": quality,
                "optimize": True,
                "subsampling": 0 if output_format == "JPEG" else "keep"
            }
            
            try:
                composite.save(output_path, **save_args)
            except OSError as e:
                raise RuntimeError(f"Ошибка сохранения файла: {e}") from e

    except UnidentifiedImageError as e:
        logger.error(f"Некорректный формат изображения: {e}")
        raise RuntimeError("Невозможно открыть изображение: неверный формат файла") from e
    except Exception as e:
        logger.error(f"Неизвестная ошибка: {e}", exc_info=True)
        raise RuntimeError(f"Ошибка обработки изображений: {e}") from e
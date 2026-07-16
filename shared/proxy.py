import aiofiles
from pathlib import Path
from typing import List

class ProxyManager:
    @staticmethod
    async def read_proxy(file_path: str) -> List[str]:
        """
        Асинхронно читает список прокси из файла
        """
        try:
            async with aiofiles.open(file_path, 'r') as f:
                content = await f.read()
                return content.strip()
        except FileNotFoundError:
            return []

    @staticmethod
    async def save_proxy(file_path: str, proxy: str) -> None:
        """
        Асинхронно сохраняет список прокси в файл
        """
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        async with aiofiles.open(file_path, 'w') as f:
            await f.write(proxy)

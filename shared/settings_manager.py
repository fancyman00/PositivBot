import json
import os
import asyncio
from typing import Optional
from pathlib import Path

class SettingsManager:
    """Менеджер настроек, использующий файлы для хранения"""
    
    def __init__(self):
        # Определяем путь к файлу настроек
        self.settings_file = Path("data/settings.json")
        self.settings_file.parent.mkdir(exist_ok=True)
        
        # Создаем файл с дефолтными настройками, если его нет
        if not self.settings_file.exists():
            self._create_default_settings()
    
    def _create_default_settings(self):
        """Создает файл с дефолтными настройками"""
        default_settings = {
            "privacy_policy_url": "",
            "proxy": "",
            "proxy_list": []
        }
        with open(self.settings_file, 'w', encoding='utf-8') as f:
            json.dump(default_settings, f, indent=4, ensure_ascii=False)
    
    def _read_settings(self) -> dict:
        """Читает настройки из файла"""
        try:
            with open(self.settings_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self._create_default_settings()
            return self._read_settings()
    
    def _write_settings(self, settings: dict):
        """Записывает настройки в файл"""
        with open(self.settings_file, 'w', encoding='utf-8') as f:
            json.dump(settings, f, indent=4, ensure_ascii=False)
    
    async def get_privacy_policy_url(self) -> Optional[str]:
        """Получить ссылку на политику конфиденциальности из файла"""
        try:
            settings = self._read_settings()
            return settings.get("privacy_policy_url", "")
        except Exception as e:
            print(f"Ошибка получения настроек из файла: {e}")
            return ""
    
    async def set_privacy_policy_url(self, url: str) -> bool:
        """Установить ссылку на политику конфиденциальности в файл"""
        try:
            settings = self._read_settings()
            old_url = settings.get("privacy_policy_url", "")
            settings["privacy_policy_url"] = url
            self._write_settings(settings)
            
            # Отправляем уведомление об изменении ссылки
            try:
                from broker import broadcast_response_command
                if url and url.strip():
                    notification = (
                        "✅ <b>Ссылка на политику конфиденциальности обновлена!</b>\n\n"
                        f"Новая ссылка: {url}\n\n"
                        "Пользователи теперь смогут ознакомиться с политикой конфиденциальности."
                    )
                else:
                    notification = (
                        "❌ <b>Ссылка на политику конфиденциальности удалена!</b>\n\n"
                        "Пользователи не смогут ознакомиться с политикой конфиденциальности. "
                        "Рекомендуется настроить ссылку."
                    )
                await broadcast_response_command(notification)
            except Exception as e:
                print(f"Ошибка отправки уведомления: {e}")
            
            return True
        except Exception as e:
            print(f"Ошибка сохранения настроек в файл: {e}")
            return False
    
    async def get_proxy(self) -> Optional[str]:
        """Получить прокси из файла"""
        try:
            settings = self._read_settings()
            return settings.get("proxy", "")
        except Exception as e:
            print(f"Ошибка получения прокси из файла: {e}")
            return ""
    
    async def set_proxy(self, proxy: str) -> bool:
        """Установить прокси в файл"""
        try:
            settings = self._read_settings()
            old_proxy = settings.get("proxy", "")
            settings["proxy"] = proxy
            self._write_settings(settings)
            
            # Отправляем уведомление об изменении прокси
            try:
                from broker import broadcast_response_command
                if proxy and proxy.strip():
                    notification = (
                        "✅ <b>Прокси обновлен!</b>\n\n"
                        f"Новый прокси: <code>{proxy}</code>\n\n"
                        "ElevenLabs теперь будет использовать этот прокси для генерации голоса."
                    )
                else:
                    notification = (
                        "❌ <b>Прокси отключен!</b>\n\n"
                        "ElevenLabs будет работать без прокси. "
                        "Рекомендуется настроить прокси для стабильной работы."
                    )
                await broadcast_response_command(notification)
            except Exception as e:
                print(f"Ошибка отправки уведомления: {e}")
            
            return True
        except Exception as e:
            print(f"Ошибка сохранения прокси в файл: {e}")
            return False
    
    async def get_proxy_list(self) -> list:
        """Получить список прокси из файла"""
        try:
            settings = self._read_settings()
            return settings.get("proxy_list", [])
        except Exception as e:
            print(f"Ошибка получения списка прокси из файла: {e}")
            return []
    
    async def add_proxy_to_list(self, proxy: str) -> bool:
        """Добавить прокси в список"""
        try:
            settings = self._read_settings()
            proxy_list = settings.get("proxy_list", [])
            
            # Добавляем новый прокси, если его нет
            if proxy not in proxy_list:
                proxy_list.append(proxy)
                settings["proxy_list"] = proxy_list
                self._write_settings(settings)
                return True
            return False
        except Exception as e:
            print(f"Ошибка добавления прокси в список: {e}")
            return False
    
    async def remove_proxy_from_list(self, proxy: str) -> bool:
        """Удалить прокси из списка"""
        try:
            settings = self._read_settings()
            proxy_list = settings.get("proxy_list", [])
            
            if proxy in proxy_list:
                proxy_list.remove(proxy)
                settings["proxy_list"] = proxy_list
                
                # Если удаляемый прокси был активным, сбрасываем активный прокси
                if settings.get("proxy") == proxy:
                    settings["proxy"] = ""
                
                self._write_settings(settings)
                return True
            return False
        except Exception as e:
            print(f"Ошибка удаления прокси из списка: {e}")
            return False

    async def auto_select_proxy(self) -> Optional[str]:
        """Автоматически выбирает первый рабочий прокси из списка"""
        try:
            from .proxy_validator import ProxyValidator
            
            proxy_list = await self.get_proxy_list()
            if not proxy_list:
                return None
            
            # Проверяем каждый прокси и выбираем первый рабочий
            for proxy in proxy_list:
                is_working, _ = await ProxyValidator.test_proxy(proxy, timeout=5)
                if is_working:
                    await self.set_proxy(proxy)
                    return proxy
            
            return None
        except Exception as e:
            print(f"Ошибка автоматического выбора прокси: {e}")
            return None

    async def get_working_proxy(self) -> Optional[str]:
        """Получает рабочий прокси (активный или автоматически выбирает новый)"""
        try:
            # Сначала проверяем текущий активный прокси
            current_proxy = await self.get_proxy()
            if current_proxy:
                from .proxy_validator import ProxyValidator
                is_working, _ = await ProxyValidator.test_proxy(current_proxy, timeout=5)
                if is_working:
                    return current_proxy
            
            # Если активный прокси не работает, пытаемся выбрать новый
            return await self.auto_select_proxy()
        except Exception as e:
            print(f"Ошибка получения рабочего прокси: {e}")
            return None
    
    async def get_all_settings(self) -> dict:
        """Получить все настройки из файла"""
        try:
            return self._read_settings()
        except Exception as e:
            print(f"Ошибка получения всех настроек из файла: {e}")
            return {}
    
    async def set_all_settings(self, settings_dict: dict) -> bool:
        """Установить все настройки в файл"""
        try:
            self._write_settings(settings_dict)
            return True
        except Exception as e:
            print(f"Ошибка сохранения всех настроек в файл: {e}")
            return False

# Глобальный экземпляр менеджера настроек
settings_manager = SettingsManager() 
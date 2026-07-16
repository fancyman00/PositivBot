import asyncio
import aiohttp
import re
from typing import Optional, Tuple
from urllib.parse import urlparse

class ProxyValidator:
    """Валидатор прокси для проверки их работоспособности"""
    
    @staticmethod
    def validate_proxy_format(proxy: str) -> Tuple[bool, str]:
        """Проверяет формат прокси"""
        if not proxy:
            return False, "Прокси не может быть пустым"
        
        # Проверяем формат прокси: http://user:pass@host:port
        pattern = r'^http://[^:]+:[^@]+@[^:]+:\d+$'
        
        if re.match(pattern, proxy):
            return True, "Формат прокси корректен"
        
        return False, "Неверный формат прокси. Используйте формат:\n" \
                     "http://user:pass@host:port\n\n" \
                     "Пример: http://username:password@proxy.example.com:8080"
    
    @staticmethod
    async def test_proxy(proxy: str, timeout: int = 10) -> Tuple[bool, str]:
        """Тестирует прокси на работоспособность"""
        try:
            # Проверяем формат
            is_valid, message = ProxyValidator.validate_proxy_format(proxy)
            if not is_valid:
                return False, message
            
            # Настройки для тестирования
            test_url = "http://httpbin.org/ip"
            
            # Создаем сессию с прокси
            connector = aiohttp.TCPConnector(ssl=False)
            timeout_obj = aiohttp.ClientTimeout(total=timeout)
            
            async with aiohttp.ClientSession(
                connector=connector, 
                timeout=timeout_obj
            ) as session:
                async with session.get(test_url, proxy=proxy) as response:
                    if response.status == 200:
                        data = await response.json()
                        ip = data.get('origin', 'Неизвестно')
                        return True, f"✅ Прокси работает! IP: {ip}"
                    else:
                        return False, f"❌ Прокси не отвечает (статус: {response.status})"
                        
        except asyncio.TimeoutError:
            return False, "❌ Прокси не отвечает (таймаут)"
        except aiohttp.ClientProxyConnectionError:
            return False, "❌ Не удается подключиться к прокси"
        except aiohttp.ClientConnectorError:
            return False, "❌ Ошибка подключения к прокси"
        except Exception as e:
            return False, f"❌ Ошибка тестирования: {str(e)}"
    
    @staticmethod
    async def test_proxy_list(proxy_list: list, timeout: int = 5) -> list:
        """Тестирует список прокси и возвращает результаты"""
        results = []
        
        for proxy in proxy_list:
            is_working, message = await ProxyValidator.test_proxy(proxy, timeout)
            results.append({
                'proxy': proxy,
                'working': is_working,
                'message': message
            })
        
        return results
    
    @staticmethod
    def parse_proxy(proxy: str) -> Optional[dict]:
        """Парсит прокси и возвращает компоненты"""
        try:
            parsed = urlparse(proxy)
            
            # Извлекаем хост и порт
            host_port = parsed.netloc.split('@')[-1] if '@' in parsed.netloc else parsed.netloc
            host, port = host_port.split(':')
            
            # Извлекаем логин и пароль
            auth = None
            if '@' in parsed.netloc:
                auth_part = parsed.netloc.split('@')[0]
                if ':' in auth_part:
                    username, password = auth_part.split(':')
                    auth = {'username': username, 'password': password}
            
            return {
                'scheme': parsed.scheme,
                'host': host,
                'port': int(port),
                'auth': auth
            }
        except Exception:
            return None 
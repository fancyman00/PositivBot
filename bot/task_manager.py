import redis
from config import settings
from loguru import logger


class BackgroundTaskManager:
    def __init__(
        self,
        host=settings.REDIS.HOST,
        port=settings.REDIS.PORT,
        username=settings.REDIS.USER,
        password=settings.REDIS.PASS,
        db=0,
    ):
        self.redis = redis.StrictRedis(
            host=host, port=port, username=username, password=password, db=db, decode_responses=True
        )
        # Убираем flushdb() из конструктора, так как это может очищать данные других пользователей
        
    def create_task(self, user_id, task_id):
        # Устанавливаем ключ с TTL (время жизни), чтобы избежать застревания
        self.redis.set(f"task:{user_id}", task_id, ex=3600 * 4)  # TTL 4 часа

    def is_task_running(self, user_id):
        return self.redis.exists(f"task:{user_id}")

    def remove_task(self, user_id):
        self.redis.delete(f"task:{user_id}")
        
    def clear_user_data(self, user_id):
        """Полная очистка всех данных пользователя при перезапуске"""
        try:
            # Удаляем задачу пользователя
            self.redis.delete(f"task:{user_id}")
            
            # Удаляем все ключи, связанные с пользователем
            pattern = f"*:{user_id}"
            keys = self.redis.keys(pattern)
            if keys:
                self.redis.delete(*keys)
                
            # Удаляем все ключи с префиксом user_id
            pattern = f"{user_id}:*"
            keys = self.redis.keys(pattern)
            if keys:
                self.redis.delete(*keys)
                
            logger.info(f"Очищены все данные пользователя {user_id} из Redis")
        except Exception as e:
            logger.error(f"Ошибка при очистке данных пользователя {user_id}: {e}")
            
    def flush_all(self):
        """Очистка всех данных (использовать только при необходимости)"""
        self.redis.flushdb()
        logger.info("Очищены все данные Redis")

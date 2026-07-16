import asyncio
from task import video_task
from collections import defaultdict
from loguru import logger
import time

async def test():
    start = time.time()
    try:
        # Явно ожидаем выполнение видеозадачи
        await video_task(
            company_name='123',
            telegram_id='1022568086',
            id=1
        )
        return {'status': 'success', 'duration': time.time() - start}
    except Exception as e:
        return {'status': 'error', 'error': str(e), 'duration': time.time() - start}

async def load_test(users_count: int = 10):
    metrics = defaultdict(list)
    tasks = []
    start_time = time.time()

    for i in range(users_count):
        task = asyncio.create_task(test())
        tasks.append(task)
        logger.info(f"Started task {i+1}")
        await asyncio.sleep(1)  # Интервал между запусками

    # Собираем результаты
    results = await asyncio.gather(*tasks)
    
    # Обработка метрик
    for result in results:
        if result['status'] == 'success':
            metrics['success'].append(result['duration'])
        else:
            metrics['errors'].append(result['error'])

    # Формирование отчета
    total_time = time.time() - start_time
    avg_time = sum(metrics['success'])/len(metrics['success']) if metrics['success'] else 0
    
    logger.info(f"\nLoad Test Results ({users_count} users):")
    logger.info(f"Total time: {total_time:.2f}s")
    logger.info(f"Average request time: {avg_time:.2f}s")
    logger.info(f"Success rate: {len(metrics['success'])}/{users_count}")
    logger.info(f"Errors ({len(metrics['errors'])}): {set(metrics['errors'])}")

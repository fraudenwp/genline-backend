from src.tasks.taskiq_setup import broker
from src.utils.logger import logger


@broker.task(schedule=[{"cron": "0 0 * * *"}])
async def cron_test_task():
    logger.info("cron_test_task tamamlandı")
    return "cron_test_task tamamlandı"

import time
import uuid
from typing import Any

import structlog
from taskiq import TaskiqMessage, TaskiqMiddleware, TaskiqResult, TaskiqScheduler
from taskiq.schedule_sources import LabelScheduleSource
from taskiq.serializers import ORJSONSerializer
from taskiq_redis import (
    ListRedisScheduleSource,
    RedisAsyncResultBackend,
    RedisStreamBroker,
)

from src.constants.env import VALKEY_WORKER_URL
from src.utils.logger import log_error, logger, setup_logging

# Initialize logging for worker processes
setup_logging(json_logs=True, log_level="INFO")


def ensure_cron_tasks_registered():
    """Import all scheduled (cron) task modules to register them with broker"""
    try:
        # Import all scheduled tasks
        from src.tasks.categories.test.cron_test import cron_test_task

        # Note: Automation tasks are imported in WorkerStartupMiddleware to avoid circular imports
        # since they depend on the broker being fully initialized

        logger.info("All scheduled task modules imported successfully")
    except Exception as e:
        logger.error(f"Error importing task modules: {e}")
        raise


class WorkerStartupMiddleware(TaskiqMiddleware):
    """Middleware to execute tasks when worker starts up"""

    async def startup(self) -> None:
        logger.info("Worker startup middleware initializing")

        try:
            # Import automation tasks here to avoid circular imports
            # (they need the broker to be fully initialized first)
            # These imports register the tasks with the broker - they don't need to be used directly
            from src.tasks.categories.automation.execute_automation import execute_automation_task  # noqa: F401
            from src.tasks.categories.automation.execute_automation_block import execute_automation_block_task  # noqa: F401
            from src.tasks.categories.templates.seed_templates import seed_templates_task  # noqa: F401
            logger.info("Automation tasks registered successfully")

            # Execute the startup tasks
            from src.tasks.categories.test.test import (
                test_task,
            )

            await test_task.kiq()
            # Other startup tasks can be added here
            logger.info("Worker startup tasks completed successfully")
        except Exception as e:
            logger.error(f"Critical: Worker startup tasks failed: {e}")
            # Critical startup failures için worker'ı durdur
            raise SystemExit(f"Worker startup failed: {e}")


class TaskLoggingMiddleware(TaskiqMiddleware):
    async def startup(self) -> None:
        logger.info("TaskiqMiddleware startup")
        # print all tasks
        # logger.info(f"Registered tasks: {list(self.broker.tasks.keys())}")

    async def pre_execute(self, message: TaskiqMessage) -> TaskiqMessage:
        structlog.contextvars.clear_contextvars()

        # Set worker_trace_id for this task execution
        # This allows tracking all logs within the same task
        task_trace_id = message.task_id or str(uuid.uuid4())
        structlog.contextvars.bind_contextvars(
            worker_trace_id=task_trace_id,
            task_name=message.task_name,
        )

        # Store start time in message labels for duration calculation
        message.labels["task_start_time"] = time.time()

        # Log task start
        logger.info(
            "Task started",
            task_args=message.args,
            task_kwargs=message.kwargs,
        )
        return message

    async def post_execute(self, message: TaskiqMessage, result: Any) -> Any:
        # Calculate execution duration
        start_time = message.labels.get("task_start_time", time.time())
        duration = time.time() - start_time

        # Log successful completion
        logger.info(
            "Task completed successfully",
            duration_seconds=round(duration, 2),
            result_preview=str(result)[:200] if result else None,
        )

        # Convert result to a dictionary if it's an instance of TaskiqResult
        # result_dict = result.dict() if hasattr(result, "dict") else result

        # Log task details to the database
        # async for db in get_session():
        #     db.add(
        #         TaskiqLog(
        #             task_id=message.task_id,
        #             task_name=message.task_name,
        #             args=json.dumps(message.args),  # Convert args to JSON
        #             kwargs=json.dumps(message.kwargs),  # Convert kwargs to JSON
        #             status="success",
        #             result=result_dict,  # Ensure result is a dictionary
        #         )
        #     )
        #     await db.commit()
        return result

    async def on_error(
        self,
        message: TaskiqMessage,
        result: "TaskiqResult[Any]",
        exception: Exception,
    ) -> None:
        # Calculate execution duration even for failed tasks
        start_time = message.labels.get("task_start_time", time.time())
        duration = time.time() - start_time

        # Log error details
        logger.error(
            "Task failed",
            duration_seconds=round(duration, 2),
            error_message=str(exception),
            error_type=type(exception).__name__,
            result=str(result)[:200] if result else None,
            exc_info=True,
        )

        # Convert result to a dictionary if it's an instance of TaskiqResult
        # result_dict = result.dict() if hasattr(result, "dict") else result

        # Log task failure details to the database
        # async for db in get_session():
        #     db.add(
        #         TaskiqLog(
        #             task_id=message.task_id,
        #             task_name=message.task_name,
        #             args=json.dumps(message.args),  # Convert args to JSON
        #             kwargs=json.dumps(message.kwargs),  # Convert kwargs to JSON
        #             status="failed",
        #             result=result_dict,  # Ensure result is a dictionary
        #         )
        #     )
        #     await db.commit()

    async def post_save(self, message: TaskiqMessage, result: Any) -> None:
        pass



# =============================================================================
# Broker Configuration
# =============================================================================
def create_broker(url: str) -> RedisStreamBroker:
    """Create and configure a RedisStreamBroker instance."""
    try:
        # Initialize broker
        b = RedisStreamBroker(url=url)
        b.serializer = ORJSONSerializer()

        # Add middlewares
        middlewares = [
            WorkerStartupMiddleware(),
            TaskLoggingMiddleware(),
        ]
        b.add_middlewares(*middlewares)
        return b
    except Exception as e:
        log_error(logger, "Broker creation failed", e, {"url": url})
        raise


# =============================================================================
# Broker Instance
# =============================================================================
broker = create_broker(VALKEY_WORKER_URL)
logger.info("Single broker initialized")

# =============================================================================
# Schedule Source
# =============================================================================
try:
    redis_schedule_source = ListRedisScheduleSource(url=VALKEY_WORKER_URL)
    logger.info("Redis schedule source initialized")
except Exception as e:
    log_error(
        logger,
        "Taskiq Redis schedule source creation failed",
        e,
        component="taskiq_redis_schedule",
    )
    raise

# =============================================================================
# Scheduler
# =============================================================================
scheduler = TaskiqScheduler(
    broker,
    [
        redis_schedule_source,
        LabelScheduleSource(broker),
    ],
)
logger.info("Scheduler initialized")

# Import scheduled tasks AFTER broker and scheduler are created
ensure_cron_tasks_registered()

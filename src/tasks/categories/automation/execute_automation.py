"""
Execute complete automation workflow.
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import select
from src.tasks.taskiq_setup import broker
from src.models.database import db
from src.models.sqlmodels.automation import (
    Automation,
    AutomationBlock,
    AutomationBlockConnection,
    AutomationExecution,
    AutomationExecutionCreate,
)
from src.tasks.categories.automation.execute_automation_block import (
    execute_automation_block_task,
)
from src.utils.logger import logger


@broker.task
async def execute_automation_task(
    automation_id: str,
    user_id: str,
    starting_block_id: Optional[str] = None,
    runtime_input: Optional[dict] = None,
):
    """
    Execute an automation workflow.

    Args:
        automation_id: Automation ID to execute
        user_id: User ID who triggered the automation
        starting_block_id: Optional specific block to start from

    Returns:
        Dictionary with execution result and execution ID
    """
    execution_id = None

    try:
        async with db.get_long_running_session_context() as session:
            # Verify automation exists and belongs to user
            automation_query = select(Automation).where(
                Automation.id == automation_id, Automation.user_id == user_id
            )
            automation_result = await session.execute(automation_query)
            automation = automation_result.scalar_one_or_none()

            if not automation:
                raise ValueError(
                    f"Automation {automation_id} not found for user {user_id}"
                )

            # Create execution record
            execution = AutomationExecution(
                **AutomationExecutionCreate(
                    automation_id=automation_id,
                    status="running",
                ).model_dump(),
                user_id=user_id,
            )
            session.add(execution)
            await session.commit()
            await session.refresh(execution)
            execution_id = execution.id

            logger.info(
                f"Starting automation execution {execution_id} for automation {automation_id}"
            )

            # Determine starting blocks
            if starting_block_id:
                # Start from specific block
                starting_blocks = [starting_block_id]
                logger.info(f"Starting from specific block: {starting_block_id}")
            else:
                # Find entry blocks (blocks with no incoming connections)
                # Get all blocks for this automation
                blocks_query = select(AutomationBlock).where(
                    AutomationBlock.automation_id == automation_id
                )
                blocks_result = await session.execute(blocks_query)
                all_blocks = blocks_result.scalars().all()

                if not all_blocks:
                    raise ValueError(f"No blocks found in automation {automation_id}")

                # Get all blocks that have incoming connections
                connections_query = select(AutomationBlockConnection.to_block_id).where(
                    AutomationBlockConnection.from_block_id.in_(
                        [b.id for b in all_blocks]
                    )
                )
                connections_result = await session.execute(connections_query)
                blocks_with_incoming = {row[0] for row in connections_result.fetchall()}

                # Entry blocks are those without incoming connections
                starting_blocks = [
                    block.id
                    for block in all_blocks
                    if block.id not in blocks_with_incoming
                ]

                if not starting_blocks:
                    # If no entry blocks found, all blocks might be in a cycle
                    # Use the first block as starting point
                    starting_blocks = [all_blocks[0].id]
                    logger.warning(
                        f"No entry blocks found, starting with first block: {starting_blocks[0]}"
                    )
                else:
                    logger.info(f"Found {len(starting_blocks)} entry blocks")

            # Trigger all starting blocks
            for block_id in starting_blocks:
                logger.info(f"Triggering starting block: {block_id}")
                await execute_automation_block_task.kiq(
                    execution_id=execution_id,
                    block_id=block_id,
                    input_data={"runtime_input": runtime_input}
                    if runtime_input
                    else None,
                )

            return {
                "execution_id": execution_id,
                "automation_id": automation_id,
                "status": "running",
                "starting_blocks": starting_blocks,
                "triggered_count": len(starting_blocks),
            }

    except Exception as e:
        logger.error(f"Error executing automation {automation_id}: {e}", exc_info=True)

        # Update execution status to failed if it was created
        if execution_id:
            try:
                async with db.get_session_context() as session:
                    error_query = select(AutomationExecution).where(
                        AutomationExecution.id == execution_id
                    )
                    error_result = await session.execute(error_query)
                    error_execution = error_result.scalar_one_or_none()

                    if error_execution:
                        error_execution.status = "failed"
                        error_execution.error_message = str(e)
                        error_execution.completed_at = datetime.now()
                        await session.commit()
            except Exception as update_error:
                logger.error(f"Error updating execution status: {update_error}")

        raise

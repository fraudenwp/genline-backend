"""
Execute automation block and trigger connected blocks.
"""

from datetime import datetime
from typing import Dict, Any, Optional
from sqlalchemy import select
from src.tasks.taskiq_setup import broker
from src.models.database import db
from src.models.sqlmodels.automation import (
    AutomationBlock,
    AutomationBlockConnection,
    AutomationBlockExecution,
    AutomationBlockExecutionCreate,
    AutomationExecution,
)
from src.tasks.categories.automation.blocks.background_remove_block import (
    execute_background_remove_block,
)
from src.tasks.categories.automation.blocks.image_generator_block import (
    execute_image_generator_block,
)
from src.tasks.categories.automation.blocks.input_block import execute_input_block
from src.tasks.categories.automation.blocks.prompt_enhancer_block import (
    execute_prompt_enhancer_block,
)
from src.tasks.categories.automation.blocks.style_block import execute_style_block
from src.tasks.categories.automation.blocks.video_generator_block import (
    execute_video_generator_block,
)
from src.utils.logger import logger


async def execute_block_by_type(
    block: AutomationBlock, input_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Route block execution to appropriate block-specific task.

    Args:
        block: AutomationBlock instance to execute
        input_data: Optional input data from previous block

    Returns:
        Dictionary containing execution output

    Raises:
        ValueError: If block type is unknown
        Exception: If block execution fails
    """
    if block.type == "background-remove":
        return await execute_background_remove_block(block, input_data)
    elif block.type == "image-generator":
        return await execute_image_generator_block(block, input_data)
    elif block.type == "input":
        return await execute_input_block(block, input_data)
    elif block.type == "prompt-enhancer":
        return await execute_prompt_enhancer_block(block, input_data)
    elif block.type == "style":
        return await execute_style_block(block, input_data)
    elif block.type == "video-generator":
        return await execute_video_generator_block(block, input_data)
    else:
        raise ValueError(f"Unknown block type: {block.type}")


@broker.task
async def execute_automation_block_task(
    execution_id: str, block_id: str, input_data: Optional[Dict[str, Any]] = None
):
    """
    Execute a single automation block and trigger connected blocks.

    Args:
        execution_id: AutomationExecution ID
        block_id: AutomationBlock ID to execute
        input_data: Optional input data from previous block

    Returns:
        Dictionary with execution result
    """
    block_execution_id = None

    try:
        async with db.get_long_running_session_context() as session:
            # Get block details
            block_query = select(AutomationBlock).where(AutomationBlock.id == block_id)
            block_result = await session.execute(block_query)
            block = block_result.scalar_one_or_none()

            if not block:
                raise ValueError(f"Block {block_id} not found")

            # Create block execution record
            block_execution = AutomationBlockExecution(
                **AutomationBlockExecutionCreate(
                    execution_id=execution_id,
                    block_id=block_id,
                    status="running",
                    input_data=input_data,
                ).model_dump()
            )
            session.add(block_execution)
            await session.commit()
            await session.refresh(block_execution)
            block_execution_id = block_execution.id

            logger.info(
                f"Starting block execution {block_execution_id} for block {block_id}"
            )

            # Execute the block based on its type
            output = await execute_block_by_type(block, input_data)

            # Update block execution with output
            block_execution.status = "completed"
            block_execution.output_data = output
            block_execution.completed_at = datetime.now()
            await session.commit()

            logger.info(f"Block execution {block_execution_id} completed successfully")

            # Find all connected blocks (outgoing connections)
            connections_query = select(AutomationBlockConnection).where(
                AutomationBlockConnection.from_block_id == block_id
            )
            connections_result = await session.execute(connections_query)
            connections = connections_result.scalars().all()

            # Trigger connected blocks in parallel
            if connections:
                logger.info(f"Triggering {len(connections)} connected blocks")

                # Prepare output data for next blocks
                next_input_data = output  # Pass the entire output to the next block

                # Trigger each connected block
                for connection in connections:
                    logger.info(f"Triggering block {connection.to_block_id}")
                    await execute_automation_block_task.kiq(
                        execution_id=execution_id,
                        block_id=connection.to_block_id,
                        input_data=next_input_data,
                    )
            else:
                # This is a terminal block (no outgoing connections)
                # Check if all blocks in this execution are completed
                logger.info(
                    "Terminal block reached, checking if automation execution is complete"
                )

                # Get all block executions for this automation execution
                all_blocks_query = select(AutomationBlockExecution).where(
                    AutomationBlockExecution.execution_id == execution_id
                )
                all_blocks_result = await session.execute(all_blocks_query)
                all_block_executions = all_blocks_result.scalars().all()

                # Check if all blocks are completed or failed
                all_done = all(
                    be.status in ["completed", "failed"] for be in all_block_executions
                )

                if all_done:
                    # Update automation execution status
                    execution_query = select(AutomationExecution).where(
                        AutomationExecution.id == execution_id
                    )
                    execution_result = await session.execute(execution_query)
                    automation_execution = execution_result.scalar_one_or_none()

                    if automation_execution:
                        # Check if any block failed
                        any_failed = any(
                            be.status == "failed" for be in all_block_executions
                        )

                        automation_execution.status = (
                            "failed" if any_failed else "completed"
                        )
                        automation_execution.completed_at = datetime.now()
                        await session.commit()

                        logger.info(
                            f"Automation execution {execution_id} marked as {automation_execution.status}"
                        )

            return {
                "block_execution_id": block_execution_id,
                "status": "completed",
                "output": output,
                "triggered_blocks": len(connections) if connections else 0,
            }

    except Exception as e:
        logger.error(f"Error executing automation block {block_id}: {e}", exc_info=True)

        # Update block execution with error if it was created
        if block_execution_id:
            try:
                async with db.get_session_context() as session:
                    error_query = select(AutomationBlockExecution).where(
                        AutomationBlockExecution.id == block_execution_id
                    )
                    error_result = await session.execute(error_query)
                    error_execution = error_result.scalar_one_or_none()

                    if error_execution:
                        error_execution.status = "failed"
                        error_execution.error_message = str(e)
                        error_execution.completed_at = datetime.now()
                        await session.commit()
            except Exception as update_error:
                logger.error(f"Error updating block execution status: {update_error}")

        raise

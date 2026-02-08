"""
Input Block Task - Provides input data to automation workflow.
"""

from typing import Dict, Any, Optional
from src.tasks.taskiq_setup import broker
from src.models.sqlmodels.automation import AutomationBlock
from src.utils.logger import logger


@broker.task
async def execute_input_block(
    block: AutomationBlock, input_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Execute input block - provides static or dynamic input to the workflow.

    Args:
        block: AutomationBlock instance with input type
        input_data: Optional input data (not typically used for input blocks)

    Returns:
        Dictionary with input data:
            - output_type: "data"
            - data: The input values configured in the block

    Raises:
        Exception: If block execution fails
    """
    try:
        logger.info(f"Executing input block {block.id}")

        # Use runtime input if provided, otherwise fall back to block config
        if input_data and input_data.get("runtime_input"):
            prompt = input_data["runtime_input"].get("prompt", "")
        else:
            config = block.config or {}
            structured_input = config.get("structuredInput", {})
            prompt = structured_input.get("prompt", "")

        logger.info(
            f"Input block providing prompt: {prompt[:50] if prompt else 'empty'}..."
        )

        return {
            "output_type": "text",
            "data": {
                "text": prompt,
            },
        }

    except Exception as e:
        logger.error(f"Error executing input block: {e}", exc_info=True)
        raise

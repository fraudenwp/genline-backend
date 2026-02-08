"""
Input Block Task - Provides input data to automation workflow.
"""
from typing import Dict, Any, Optional
from src.tasks.taskiq_setup import broker
from src.models.sqlmodels.automation import AutomationBlock
from src.utils.logger import logger


@broker.task
async def execute_input_block(
    block: AutomationBlock,
    input_data: Optional[Dict[str, Any]] = None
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

        # Extract config from block
        config = block.config or {}
        structured_input = config.get("structuredInput", {})

        # Get input values from config
        text_input = structured_input.get("textInput", "")
        number_input = structured_input.get("numberInput")
        json_input = structured_input.get("jsonInput")

        logger.info(f"Input block providing data: text={text_input[:50] if text_input else 'empty'}...")

        return {
            "output_type": "data",
            "data": {
                "text": text_input,
                "number": number_input,
                "json": json_input,
                "raw": structured_input,
            }
        }

    except Exception as e:
        logger.error(f"Error executing input block: {e}", exc_info=True)
        raise

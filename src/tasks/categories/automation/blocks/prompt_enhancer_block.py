"""
Prompt Enhancer Block Task - Enhances text prompts using GPT-5 Nano.
"""

from typing import Dict, Any, Optional
from src.tasks.taskiq_setup import broker
from src.models.sqlmodels.automation import AutomationBlock
from src.services.wiroai import WiroAIService
from src.utils.logger import logger


@broker.task
async def execute_prompt_enhancer_block(
    block: AutomationBlock, input_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Execute prompt enhancer block using GPT-5 Nano.

    Args:
        block: AutomationBlock instance with prompt-enhancer type
        input_data: Must contain text from a previous input block

    Returns:
        Dictionary with enhanced prompt text:
            - output_type: "text"
            - data: { text: enhanced_prompt }
    """
    try:
        logger.info(f"Executing prompt enhancer block {block.id}")

        if not input_data or "data" not in input_data:
            raise ValueError(
                "Prompt enhancer block requires text input from a previous block"
            )

        text = input_data.get("data", {}).get("text", "")
        if not text:
            raise ValueError("No text provided from previous block")

        logger.info(f"Enhancing prompt: {text[:80]}...")

        async with WiroAIService() as wiro:
            enhanced = await wiro.enhance_prompt(text)

        logger.info(f"Prompt enhanced: {enhanced[:120]}...")

        return {
            "output_type": "text",
            "data": {
                "text": enhanced,
                "original_text": text,
            },
        }

    except Exception as e:
        logger.error(f"Error executing prompt enhancer block: {e}", exc_info=True)
        raise

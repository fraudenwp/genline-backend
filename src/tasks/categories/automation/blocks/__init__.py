"""Automation block tasks - each block type has its own task"""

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

__all__ = [
    "execute_background_remove_block",
    "execute_image_generator_block",
    "execute_input_block",
    "execute_prompt_enhancer_block",
    "execute_style_block",
    "execute_video_generator_block",
]

"""Automation block tasks - each block type has its own task"""

from src.tasks.categories.automation.blocks.image_generator_block import execute_image_generator_block
from src.tasks.categories.automation.blocks.input_block import execute_input_block

__all__ = ["execute_image_generator_block", "execute_input_block"]

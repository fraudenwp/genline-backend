"""
Background Remove Block Task - Remove background from an image using WiroAI.
"""

from typing import Dict, Any, Optional
from src.tasks.taskiq_setup import broker
from src.models.sqlmodels.automation import AutomationBlock
from src.services.wiroai import WiroAIService
from src.utils.logger import logger
from src.utils.s3_wrapper import S3ClientWrapper
from src.constants.env import R2_BUCKET_NAME
import httpx
from io import BytesIO
from uuid import uuid4


@broker.task
async def execute_background_remove_block(
    block: AutomationBlock, input_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Execute background remove block using WiroAI service.

    Args:
        block: AutomationBlock instance with background-remove type
        input_data: Must contain image URL from a previous image-generator block

    Returns:
        Dictionary with processed image URL:
            - output_type: "image_url"
            - data: {
                url: R2 presigned URL,
                r2_key: R2 storage key,
                original_url: Original image URL,
                wiro_task_id: WiroAI task ID,
              }

    Raises:
        Exception: If background removal fails
    """
    try:
        logger.info(f"Executing background remove block {block.id}")

        if not input_data or "data" not in input_data:
            raise ValueError(
                "Background remove block requires an image URL from a previous block"
            )

        image_url = input_data.get("data", {}).get("url", "")
        if not image_url:
            raise ValueError("No image URL provided from previous block")

        logger.info(f"Removing background from: {image_url[:80]}...")

        async with WiroAIService() as wiro:
            result = await wiro.remove_background(image_url)

        outputs = result.get("outputs", [])
        if not outputs:
            raise ValueError("No output returned by WiroAI remove-background")

        processed_url = outputs[0].get("url")
        if not processed_url:
            raise ValueError("No image URL in WiroAI remove-background response")

        logger.info(f"Background removed successfully: {processed_url}")

        # Download processed image
        async with httpx.AsyncClient() as client:
            response = await client.get(processed_url)
            response.raise_for_status()
            image_data = response.content

        # Upload to R2 storage
        file_extension = outputs[0].get("name", "image.png").split(".")[-1]
        r2_key = f"automation/{block.id}/{uuid4()}.{file_extension}"

        async with S3ClientWrapper() as s3:
            await s3.upload_fileobj(
                fileobj=BytesIO(image_data),
                bucket=R2_BUCKET_NAME,
                key=r2_key,
                extra_args={
                    "ContentType": outputs[0].get("contenttype", "image/png"),
                },
            )

        async with S3ClientWrapper() as s3:
            r2_url = await s3.generate_presigned_url(
                client_method="get_object",
                params={"Bucket": R2_BUCKET_NAME, "Key": r2_key},
                expires_in=3600 * 24 * 7,
            )

        logger.info(f"Processed image uploaded to R2: {r2_key}")

        return {
            "output_type": "image_url",
            "data": {
                "url": r2_url,
                "r2_key": r2_key,
                "original_url": image_url,
                "wiro_task_id": result.get("id"),
            },
        }

    except Exception as e:
        logger.error(f"Error executing background remove block: {e}", exc_info=True)
        raise

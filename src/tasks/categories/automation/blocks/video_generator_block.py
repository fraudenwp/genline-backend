"""
Video Generator Block Task - Generates videos using Kling V2.6 or Google Veo 3.1.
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
async def execute_video_generator_block(
    block: AutomationBlock, input_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Execute video generator block using Kling V2.6 or Google Veo 3.1.

    Accepts text (prompt) or image_url (first frame) from previous block.

    Returns:
        - output_type: "video_url"
        - data: { url, r2_key, prompt, model }
    """
    try:
        logger.info(f"Executing video generator block {block.id}")

        config = block.config or {}
        s = config.get("structuredInput", {})
        model = s.get("model", "kling")

        # Resolve input
        input_type = input_data.get("output_type") if input_data else None
        input_d = input_data.get("data", {}) if input_data else {}

        prompt = s.get("promptOverride", "").strip()
        image_url = None

        if input_type == "text":
            prompt = input_d.get("text", "") or prompt
        elif input_type == "styled_prompt":
            prompt = input_d.get("text", "") or prompt
        elif input_type == "image_url":
            image_url = input_d.get("url", "")

        if not prompt and not image_url:
            raise ValueError(
                "Video generator requires either a text prompt or an image input"
            )

        if not prompt:
            prompt = "Generate a video from this image"

        logger.info(f"Generating video with model={model}, prompt={prompt[:80]}...")

        async with WiroAIService() as wiro:
            if model == "veo3":
                task = await wiro.generate_video_veo(
                    prompt=prompt,
                    image_url=image_url,
                    aspect_ratio=s.get("aspectRatio", "16:9"),
                    resolution=s.get("resolution", "720p"),
                    duration_seconds=int(s.get("durationSeconds", 8)),
                    generate_audio=s.get("generateAudio", False),
                    negative_prompt=s.get("negativePrompt", ""),
                )
            else:
                task = await wiro.generate_video_kling(
                    prompt=prompt,
                    image_url=image_url,
                    duration=s.get("duration", "5"),
                    ratio=s.get("ratio", "16:9"),
                    sound=s.get("sound", "off"),
                    negative_prompt=s.get("negativePrompt", ""),
                )

        outputs = task.get("outputs", [])
        if not outputs:
            raise ValueError("No video output returned")

        video_url = outputs[0].get("url")
        if not video_url:
            raise ValueError("No video URL in output")

        logger.info(f"Video generated: {video_url[:80]}...")

        # Download and upload to R2
        async with httpx.AsyncClient(timeout=300.0) as client:
            resp = await client.get(video_url)
            resp.raise_for_status()
            video_data = resp.content

        ext = outputs[0].get("name", "video.mp4").split(".")[-1] or "mp4"
        r2_key = f"automation/{block.id}/{uuid4()}.{ext}"

        async with S3ClientWrapper() as s3:
            await s3.upload_fileobj(
                fileobj=BytesIO(video_data),
                bucket=R2_BUCKET_NAME,
                key=r2_key,
                extra_args={"ContentType": outputs[0].get("contenttype", "video/mp4")},
            )

        async with S3ClientWrapper() as s3:
            r2_url = await s3.generate_presigned_url(
                client_method="get_object",
                params={"Bucket": R2_BUCKET_NAME, "Key": r2_key},
                expires_in=3600 * 24 * 7,
            )

        logger.info(f"Video uploaded to R2: {r2_key}")

        return {
            "output_type": "video_url",
            "data": {
                "url": r2_url,
                "r2_key": r2_key,
                "prompt": prompt,
                "model": model,
            },
        }

    except Exception as e:
        logger.error(f"Error executing video generator block: {e}", exc_info=True)
        raise

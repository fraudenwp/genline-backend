"""
Style Block Task - Defines style constraints and enriches prompts.
"""
from typing import Dict, Any, Optional
from src.tasks.taskiq_setup import broker
from src.models.sqlmodels.automation import AutomationBlock
from src.utils.logger import logger

# Aspect ratio → pixel dimensions mapping
ASPECT_RATIO_DIMENSIONS = {
    "1:1":  (1024, 1024),
    "16:9": (1792, 1024),
    "9:16": (1024, 1792),
    "4:3":  (1024, 768),
    "3:4":  (768, 1024),
    "3:2":  (1536, 1024),
    "2:3":  (1024, 1536),
}

STYLE_MAP = {
    "photorealistic": "photorealistic, professional photography, 8K resolution, hyperrealistic",
    "anime": "anime style, vibrant colors, clean lines, Japanese animation",
    "oil-painting": "oil painting, artistic brushstrokes, classical technique",
    "digital-art": "digital illustration, crisp details, contemporary",
    "watercolor": "watercolor painting, soft colors, artistic",
    "sketch": "pencil sketch, hand-drawn, artistic lines",
    "3d-render": "3D render, CGI, volumetric lighting",
    "pixel-art": "pixel art, retro 8-bit aesthetic",
    "cinematic": "cinematic, movie still, dramatic framing, film grain",
    "comic": "comic book style, bold outlines, flat colors",
}

LIGHTING_MAP = {
    "natural": "natural lighting",
    "golden_hour": "golden hour lighting, warm sunset glow",
    "studio": "studio lighting, even illumination",
    "dramatic": "dramatic lighting, strong shadows",
    "soft": "soft diffused lighting",
    "neon": "neon lighting, cyberpunk glow",
    "moody": "moody atmospheric lighting",
    "backlit": "backlit, rim lighting",
}

CAMERA_MAP = {
    "medium_shot": "medium shot",
    "close_up": "close-up shot, detailed",
    "wide_angle": "wide angle shot",
    "birds_eye": "bird's eye view, overhead",
    "macro": "macro photography, extreme close-up",
    "fisheye": "fisheye lens, distorted perspective",
    "bokeh": "shallow depth of field, bokeh background",
}

MOOD_MAP = {
    "vibrant": "vibrant, lively",
    "dark": "dark, gloomy atmosphere",
    "bright": "bright, cheerful",
    "dramatic": "dramatic, tense atmosphere",
    "pastel": "soft pastel tones",
    "minimalist": "minimalist, clean",
    "cozy": "cozy, warm atmosphere",
    "futuristic": "futuristic, sci-fi",
}

COLOR_MAP = {
    "vivid": "vivid colors",
    "warm": "warm color palette",
    "cool": "cool color palette",
    "monochrome": "monochromatic",
    "pastel": "pastel colors",
    "earth": "earth tones",
    "neon": "neon colors",
}


@broker.task
async def execute_style_block(
    block: AutomationBlock,
    input_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Execute style block - enriches prompt with comprehensive style parameters.
    """
    try:
        logger.info(f"Executing style block {block.id}")

        if not input_data or "data" not in input_data:
            raise ValueError("Style block requires input data with prompt")

        base_prompt = input_data.get("data", {}).get("text", "")
        if not base_prompt:
            raise ValueError("No prompt provided from input block")

        config = block.config or {}
        s = config.get("structuredInput", {})

        # Dimensions from aspect ratio
        aspect_ratio = s.get("aspectRatio", "1:1")
        width, height = ASPECT_RATIO_DIMENSIONS.get(aspect_ratio, (1024, 1024))

        # Style parameters
        style = s.get("style", "photorealistic")
        lighting = s.get("lighting", "natural")
        camera = s.get("camera", "medium_shot")
        mood = s.get("mood", "vibrant")
        color_palette = s.get("colorPalette", "vivid")
        negative_prompt = s.get("negativePrompt", "")

        # Build enriched prompt
        parts = [base_prompt]
        if style in STYLE_MAP:
            parts.append(STYLE_MAP[style])
        if lighting in LIGHTING_MAP:
            parts.append(LIGHTING_MAP[lighting])
        if camera in CAMERA_MAP:
            parts.append(CAMERA_MAP[camera])
        if mood in MOOD_MAP:
            parts.append(MOOD_MAP[mood])
        if color_palette in COLOR_MAP:
            parts.append(COLOR_MAP[color_palette])

        enriched_prompt = ", ".join(filter(None, parts))

        logger.info(f"Style block enriched prompt: {enriched_prompt[:120]}...")

        return {
            "output_type": "styled_prompt",
            "data": {
                "text": enriched_prompt,
                "width": width,
                "height": height,
                "aspect_ratio": aspect_ratio,
                "negative_prompt": negative_prompt,
                "style": style,
                "original_prompt": base_prompt,
            }
        }

    except Exception as e:
        logger.error(f"Error executing style block: {e}", exc_info=True)
        raise

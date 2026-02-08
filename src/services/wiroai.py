import hmac
import hashlib
import time
import asyncio
from typing import Optional, Dict, Any, List
import httpx
from fastapi import HTTPException
from starlette import status

from src.constants.env import WIROAI_API_KEY, WIROAI_API_SECRET
from src.utils.logger import logger


class WiroAIService:
    """WiroAI service for AI image generation using Gemini 3 Pro Image Preview."""

    def __init__(self):
        self.api_key = WIROAI_API_KEY
        self.api_secret = WIROAI_API_SECRET
        self.base_url = "https://api.wiro.ai/v1"
        self.client = None

    def _ensure_privacy_compliance(self, negative_prompt: str) -> str:
        """
        Append GDPR/KVKK privacy compliance instructions to negative prompt.

        This ensures AI models avoid generating:
        - Real people's faces or identifiable individuals
        - Personal data or private information
        - Copyrighted material or trademarked content
        - Content that violates privacy laws (GDPR, KVKK)

        Args:
            negative_prompt: User-provided negative prompt

        Returns:
            Enhanced negative prompt with privacy compliance instructions
        """
        privacy_terms = (
            "real person, real face, identifiable person, celebrity, public figure, "
            "personal data, private information, copyrighted material, trademarked logo, "
            "brand logo, company logo, real identity, recognizable individual, "
            "specific person likeness, actual people, real human face"
        )

        if negative_prompt:
            return f"{negative_prompt}, {privacy_terms}"
        return privacy_terms

    def _generate_signature(self, nonce: str) -> str:
        """
        Generate HMAC-SHA256 signature for authentication.

        Formula: HMAC-SHA256(key=API_KEY, message=API_SECRET + NONCE)

        Args:
            nonce: Unix timestamp or random integer as string

        Returns:
            Hex-encoded HMAC-SHA256 signature
        """
        message = f"{self.api_secret}{nonce}"
        signature = hmac.new(
            self.api_key.encode(), message.encode(), hashlib.sha256
        ).hexdigest()
        return signature

    def _get_auth_headers(
        self, content_type: Optional[str] = "application/json"
    ) -> Dict[str, str]:
        """
        Generate authentication headers for WiroAI API.

        Returns:
            Dictionary with x-api-key, x-nonce, and x-signature headers
        """
        nonce = str(int(time.time()))
        signature = self._generate_signature(nonce)

        headers = {
            "x-api-key": self.api_key,
            "x-nonce": nonce,
            "x-signature": signature,
        }
        if content_type:
            headers["Content-Type"] = content_type
        return headers

    def _calculate_aspect_ratio(self, width: int, height: int) -> str:
        """
        Calculate aspect ratio from width and height.
        Maps to supported WiroAI ratios: 1:1, 2:3, 3:2, 4:3, 16:9, 21:9

        Args:
            width: Image width in pixels
            height: Image height in pixels

        Returns:
            Aspect ratio string (e.g., "1:1", "16:9")
        """

        # Calculate GCD for simplification
        def gcd(a: int, b: int) -> int:
            while b:
                a, b = b, a % b
            return a

        divisor = gcd(width, height)
        ratio_w = width // divisor
        ratio_h = height // divisor

        # Map to closest supported ratio
        ratio_str = f"{ratio_w}:{ratio_h}"
        supported_ratios = [
            "1:1",
            "2:3",
            "3:2",
            "4:3",
            "3:4",
            "16:9",
            "9:16",
            "21:9",
            "9:21",
        ]

        if ratio_str in supported_ratios:
            return ratio_str

        # Default to 1:1 if no close match
        return "1:1"

    def _determine_resolution(self, width: int, height: int) -> str:
        """
        Determine resolution tier based on dimensions.

        Args:
            width: Image width in pixels
            height: Image height in pixels

        Returns:
            Resolution string: "1K", "2K", or "4K"
        """
        max_dim = max(width, height)

        if max_dim >= 3840:  # 4K threshold
            return "4K"
        elif max_dim >= 2048:  # 2K threshold
            return "2K"
        else:
            return "1K"

    async def __aenter__(self):
        """Initialize async HTTP client."""
        try:
            self.client = httpx.AsyncClient(
                timeout=300.0,  # 5 minutes timeout for long-running tasks
            )
            return self
        except Exception as e:
            logger.error(f"WiroAI client could not be initialized: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="WiroAI client could not be initialized",
            )

    async def __aexit__(self, exc_type, exc_value, traceback):
        """Close async HTTP client."""
        if self.client is not None:
            await self.client.aclose()

    async def _submit_task(
        self,
        prompt: str,
        model: str = "google",
        aspect_ratio: str = "1:1",
        resolution: str = "1K",
        input_images: Optional[List[str]] = None,
        steps: int = 25,
        scale: float = 3.5,
        samples: int = 1,
        seed: int = 0,
        width: int = 1024,
        height: int = 1024,
        negative_prompt: str = "",
    ) -> Dict[str, Any]:
        """
        Submit a task to WiroAI API.

        Args:
            prompt: Text description for generation
            model: Model to use (google, qwen, qwen-image)
            aspect_ratio: Aspect ratio (1:1, 2:3, 3:2, 4:3, 16:9, 21:9) - for Google model
            resolution: Resolution tier (1K, 2K, 4K) - for Google model
            input_images: Optional list of reference image URLs/paths
            steps: Inference steps - for Qwen models
            scale: Guidance scale - for Qwen models
            samples: Number of images - for Qwen models
            seed: Random seed - for Qwen models
            width: Image width - for Qwen models
            height: Image height - for Qwen models

        Returns:
            API response with taskid and socketaccesstoken

        Raises:
            HTTPException: If task submission fails
        """
        try:
            # Build payload based on model
            if model in ["qwen", "qwen-image"]:
                # Qwen models require multipart/form-data
                headers = self._get_auth_headers(content_type=None)
                payload = {
                    "prompt": prompt,
                    "negativePrompt": negative_prompt,
                    "steps": str(steps),
                    "scale": str(scale),
                    "samples": str(samples),
                    "seed": str(seed),
                    "width": str(width),
                    "height": str(height),
                }
                endpoint = f"{self.base_url}/Run/qwen/qwen-image"
            elif model in ["google", "nano-banana-pro"]:
                # Google model uses JSON
                headers = self._get_auth_headers()
                payload = {
                    "prompt": prompt,
                    "aspectRatio": aspect_ratio,
                    "resolution": resolution,
                    "safetySetting": "OFF",
                }
                if input_images:
                    payload["inputImage"] = input_images
                endpoint = f"{self.base_url}/Run/google/nano-banana-pro"
            else:
                # Default to Google model
                headers = self._get_auth_headers()
                payload = {
                    "prompt": prompt,
                    "aspectRatio": aspect_ratio,
                    "resolution": resolution,
                    "safetySetting": "OFF",
                }
                endpoint = f"{self.base_url}/Run/google/nano-banana-pro"

            logger.info(f"Submitting WiroAI task with {model}: {prompt[:50]}...")

            if model in ["qwen", "qwen-image"]:
                response = await self.client.post(
                    endpoint,
                    headers=headers,
                    data=payload,
                )
            else:
                response = await self.client.post(
                    endpoint,
                    headers=headers,
                    json=payload,
                )
            response.raise_for_status()

            result = response.json()

            if not result.get("result"):
                error_msg = (
                    result.get("errors", ["Unknown error"])[0]
                    if result.get("errors")
                    else "Task submission failed"
                )
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"WiroAI task submission failed: {error_msg}",
                )

            logger.info(f"Task submitted successfully: taskid={result.get('taskid')}")
            return result

        except httpx.HTTPStatusError as e:
            logger.error(
                f"WiroAI API error: {e.response.status_code} - {e.response.text}"
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"WiroAI API error: {e.response.status_code}",
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error submitting task to WiroAI: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error submitting task to WiroAI",
            )

    async def _poll_task_status(
        self,
        task_id: str,
        max_attempts: int = 60,
        poll_interval: float = 5.0,
    ) -> Dict[str, Any]:
        """
        Poll task status until completion.

        Args:
            task_id: Task ID to poll
            max_attempts: Maximum number of polling attempts
            poll_interval: Seconds between polling attempts

        Returns:
            Task details with outputs

        Raises:
            HTTPException: If polling fails or task fails
        """
        terminal_states = ["task_postprocess_end", "task_cancel"]

        for attempt in range(max_attempts):
            try:
                headers = self._get_auth_headers()

                response = await self.client.post(
                    f"{self.base_url}/Task/Detail",
                    headers=headers,
                    json={"taskid": task_id},
                )
                response.raise_for_status()

                result = response.json()

                if not result.get("result") or not result.get("tasklist"):
                    logger.warning(
                        f"Invalid task detail response (attempt {attempt + 1}/{max_attempts})"
                    )
                    await asyncio.sleep(poll_interval)
                    continue

                task = result["tasklist"][0]
                task_status = task.get("status", "")

                logger.info(
                    f"Task {task_id} status: {task_status} (elapsed: {task.get('elapsedseconds', 0)}s)"
                )

                # Check if task is complete
                if task_status in terminal_states:
                    if task_status == "task_postprocess_end":
                        logger.info(f"Task {task_id} completed successfully")
                        return task
                    elif task_status == "task_cancel":
                        raise HTTPException(
                            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Task was cancelled",
                        )

                # Continue polling
                await asyncio.sleep(poll_interval)

            except httpx.HTTPStatusError as e:
                logger.error(
                    f"Error polling task status: {e.response.status_code} - {e.response.text}"
                )
                await asyncio.sleep(poll_interval)
                continue
            except HTTPException:
                raise
            except Exception as e:
                logger.error(f"Error polling task status: {e}", exc_info=True)
                await asyncio.sleep(poll_interval)
                continue

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Task polling timeout after {max_attempts} attempts",
        )

    async def remove_background(self, image_url: str) -> Dict[str, Any]:
        """
        Remove background from an image using WiroAI.

        Args:
            image_url: URL of the image to process

        Returns:
            Task result with outputs containing the processed image URL

        Raises:
            HTTPException: If background removal fails
        """
        try:
            headers = self._get_auth_headers(content_type=None)
            payload = {"inputImageUrl": image_url}

            logger.info(f"Submitting remove-background task for: {image_url[:80]}...")

            response = await self.client.post(
                f"{self.base_url}/Run/wiro/remove-background",
                headers=headers,
                data=payload,
            )
            response.raise_for_status()

            result = response.json()

            if not result.get("result"):
                error_msg = (
                    result.get("errors", ["Unknown error"])[0]
                    if result.get("errors")
                    else "Task submission failed"
                )
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"WiroAI remove-background failed: {error_msg}",
                )

            task_id = result.get("taskid")
            if not task_id:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="No task ID returned from WiroAI",
                )

            return await self._poll_task_status(task_id)

        except httpx.HTTPStatusError as e:
            logger.error(
                f"WiroAI API error: {e.response.status_code} - {e.response.text}"
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"WiroAI API error: {e.response.status_code}",
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error removing background: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error removing background with WiroAI",
            )

    async def enhance_prompt(self, text: str) -> str:
        """
        Enhance a prompt for image generation using GPT-5 Nano.
        """
        try:
            headers = self._get_auth_headers(content_type=None)
            payload = {
                "prompt": text,
                "systemInstructions": (
                    "You are a professional prompt engineer specializing in AI image generation. "
                    "The user's prompt may contain style parameters such as photorealistic, cinematic, lighting type, camera angle, color palette, mood, art style, or other visual specifications. "
                    "These style parameters are MANDATORY constraints — you MUST preserve them exactly as written, word for word, without modifying, replacing, or omitting any of them. "
                    "Your only job is to enrich the subject and scene description (what is depicted) with more vivid and specific details. "
                    "Do NOT add new style parameters or override existing ones. "
                    "Return only the enhanced prompt, no explanations or extra text."
                ),
            }

            logger.info(f"Submitting enhance-prompt task: {text[:80]}...")

            response = await self.client.post(
                f"{self.base_url}/Run/openai/gpt-5-nano",
                headers=headers,
                data=payload,
            )
            response.raise_for_status()

            result = response.json()

            if not result.get("result"):
                error_msg = (
                    result.get("errors", ["Unknown error"])[0]
                    if result.get("errors")
                    else "Task submission failed"
                )
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"WiroAI gpt-5-nano failed: {error_msg}",
                )

            task_id = result.get("taskid")
            if not task_id:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="No task ID returned from WiroAI",
                )

            task = await self._poll_task_status(task_id)

            import json as _json

            logger.error(
                f"GPT-5 Nano full task dump: {_json.dumps(task, default=str)[:2000]}"
            )

            # Try direct text fields on the task object
            for field in ("content", "text", "message", "response", "answer"):
                if task.get(field):
                    return str(task[field]).strip()

            outputs = task.get("outputs", [])
            if not outputs:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="No output returned by GPT-5 Nano",
                )

            output = outputs[0]

            # Try text fields on output
            for field in ("text", "content", "message", "response", "answer"):
                val = output.get(field) if isinstance(output, dict) else None
                if val and not str(val).endswith((".png", ".jpg", ".jpeg", ".webp")):
                    return str(val).strip()

            # Fallback: fetch text from CDN URL
            url = output.get("url") if isinstance(output, dict) else None
            if url:
                async with httpx.AsyncClient() as client:
                    resp = await client.get(url)
                    resp.raise_for_status()
                    return resp.text.strip()

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="GPT-5 Nano parse failed. Task dump in logs.",
            )

        except httpx.HTTPStatusError as e:
            logger.error(
                f"WiroAI API error: {e.response.status_code} - {e.response.text}"
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"WiroAI API error: {e.response.status_code}",
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error enhancing prompt: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error enhancing prompt with WiroAI",
            )

    async def generate_video_kling(
        self,
        prompt: str,
        image_url: Optional[str] = None,
        duration: str = "5",
        ratio: str = "16:9",
        sound: str = "off",
        negative_prompt: str = "",
    ) -> Dict[str, Any]:
        """Generate a video using Kling V2.6."""
        try:
            # Ensure GDPR/KVKK compliance
            privacy_compliant_negative_prompt = self._ensure_privacy_compliance(negative_prompt)

            headers = self._get_auth_headers(content_type=None)
            data: Dict[str, Any] = {
                "prompt": prompt,
                "duration": duration,
                "ratio": ratio,
                "sound": sound,
            }
            if privacy_compliant_negative_prompt:
                data["negativePrompt"] = privacy_compliant_negative_prompt

            files = None
            if image_url:
                logger.info(f"Downloading image for Kling input: {image_url[:80]}...")
                img_resp = await self.client.get(image_url)
                img_resp.raise_for_status()
                files = {"inputImage": ("input.jpg", img_resp.content, "image/jpeg")}

            logger.info(f"Submitting Kling V2.6 task: {prompt[:60]}...")
            if files:
                response = await self.client.post(
                    f"{self.base_url}/Run/klingai/kling-v2-6",
                    headers=headers,
                    data=data,
                    files=files,
                )
            else:
                response = await self.client.post(
                    f"{self.base_url}/Run/klingai/kling-v2-6",
                    headers=headers,
                    data=data,
                )
            response.raise_for_status()

            result = response.json()
            if not result.get("result"):
                error_msg = (
                    result.get("errors", ["Unknown error"])[0]
                    if result.get("errors")
                    else "Task submission failed"
                )
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Kling task failed: {error_msg}",
                )

            task_id = result.get("taskid")
            if not task_id:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="No task ID from Kling",
                )

            return await self._poll_task_status(
                task_id, max_attempts=120, poll_interval=5.0
            )

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error generating Kling video: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error generating video with Kling",
            )

    async def generate_video_veo(
        self,
        prompt: str,
        image_url: Optional[str] = None,
        aspect_ratio: str = "16:9",
        resolution: str = "720p",
        duration_seconds: int = 8,
        generate_audio: bool = False,
        negative_prompt: str = "",
    ) -> Dict[str, Any]:
        """Generate a video using Google Veo 3.1."""
        try:
            # Ensure GDPR/KVKK compliance
            privacy_compliant_negative_prompt = self._ensure_privacy_compliance(negative_prompt)

            headers = self._get_auth_headers(content_type=None)
            data: Dict[str, Any] = {
                "prompt": prompt,
                "aspectRatio": aspect_ratio,
                "resolution": resolution,
                "durationSeconds": str(duration_seconds),
                "generateAudio": "true" if generate_audio else "false",
            }
            if privacy_compliant_negative_prompt:
                data["negativePrompt"] = privacy_compliant_negative_prompt

            files = None
            if image_url:
                logger.info(f"Downloading image for Veo input: {image_url[:80]}...")
                img_resp = await self.client.get(image_url)
                img_resp.raise_for_status()
                files = {"inputImage": ("input.jpg", img_resp.content, "image/jpeg")}

            logger.info(f"Submitting Veo 3.1 task: {prompt[:60]}...")
            if files:
                response = await self.client.post(
                    f"{self.base_url}/Run/google/veo3-1",
                    headers=headers,
                    data=data,
                    files=files,
                )
            else:
                response = await self.client.post(
                    f"{self.base_url}/Run/google/veo3-1",
                    headers=headers,
                    data=data,
                )
            response.raise_for_status()

            result = response.json()
            if not result.get("result"):
                error_msg = (
                    result.get("errors", ["Unknown error"])[0]
                    if result.get("errors")
                    else "Task submission failed"
                )
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Veo task failed: {error_msg}",
                )

            task_id = result.get("taskid")
            if not task_id:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="No task ID from Veo",
                )

            return await self._poll_task_status(
                task_id, max_attempts=120, poll_interval=5.0
            )

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error generating Veo video: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error generating video with Veo",
            )

    async def generate_image(
        self,
        prompt: str,
        model: str = "google",
        width: int = 1024,
        height: int = 1024,
        steps: int = 28,
        scale: float = 4.0,
        samples: int = 1,
        seed: int = 0,
        aspect_ratio: Optional[str] = None,
        negative_prompt: str = "",
    ) -> Dict[str, Any]:
        """
        Generate an image using WiroAI API.

        Args:
            prompt: The text prompt describing the desired image
            model: Model to use (google, qwen, qwen-image)
            width: Image width in pixels
            height: Image height in pixels
            steps: Inference steps (for Qwen models)
            scale: Guidance scale (for Qwen models)
            samples: Number of images to generate (for Qwen models)
            seed: Random seed (for Qwen models, 0 = random)

        Returns:
            Dictionary containing:
                - id: Task ID
                - status: Task status
                - outputs: List of generated images with URLs
                - elapsedseconds: Generation time

        Raises:
            HTTPException: If image generation fails
        """
        try:
            # Ensure GDPR/KVKK compliance
            privacy_compliant_negative_prompt = self._ensure_privacy_compliance(negative_prompt)

            # Use provided aspect_ratio or calculate from dimensions
            if not aspect_ratio:
                aspect_ratio = self._calculate_aspect_ratio(width, height)
            resolution = self._determine_resolution(width, height)

            # Submit task
            submit_response = await self._submit_task(
                prompt=prompt,
                model=model,
                aspect_ratio=aspect_ratio,
                resolution=resolution,
                steps=steps,
                scale=scale,
                samples=samples,
                seed=seed,
                width=width,
                height=height,
                negative_prompt=privacy_compliant_negative_prompt,
            )

            task_id = submit_response.get("taskid")
            if not task_id:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="No task ID returned from WiroAI",
                )

            # Poll until completion
            task_result = await self._poll_task_status(task_id)

            logger.info(
                f"Image generation completed: {len(task_result.get('outputs', []))} outputs"
            )
            return task_result

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error generating image with WiroAI: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error generating image with WiroAI",
            )

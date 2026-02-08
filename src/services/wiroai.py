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
            self.api_key.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()
        return signature

    def _get_auth_headers(self) -> Dict[str, str]:
        """
        Generate authentication headers for WiroAI API.

        Returns:
            Dictionary with x-api-key, x-nonce, and x-signature headers
        """
        nonce = str(int(time.time()))
        signature = self._generate_signature(nonce)

        return {
            "x-api-key": self.api_key,
            "x-nonce": nonce,
            "x-signature": signature,
            "Content-Type": "application/json",
        }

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
        supported_ratios = ["1:1", "2:3", "3:2", "4:3", "3:4", "16:9", "9:16", "21:9", "9:21"]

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
        aspect_ratio: str = "1:1",
        resolution: str = "1K",
        input_images: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Submit a task to WiroAI API.

        Args:
            prompt: Text description for generation
            aspect_ratio: Aspect ratio (1:1, 2:3, 3:2, 4:3, 16:9, 21:9)
            resolution: Resolution tier (1K, 2K, 4K)
            input_images: Optional list of reference image URLs/paths

        Returns:
            API response with taskid and socketaccesstoken

        Raises:
            HTTPException: If task submission fails
        """
        try:
            headers = self._get_auth_headers()

            payload = {
                "prompt": prompt,
                "aspectRatio": aspect_ratio,
                "resolution": resolution,
                "safetySetting": "OFF",
            }

            if input_images:
                payload["inputImage"] = input_images

            logger.info(f"Submitting WiroAI task: {prompt[:50]}... (ratio={aspect_ratio}, res={resolution})")

            response = await self.client.post(
                f"{self.base_url}/Run/google/nano-banana-pro",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()

            result = response.json()

            if not result.get("result"):
                error_msg = result.get("errors", ["Unknown error"])[0] if result.get("errors") else "Task submission failed"
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"WiroAI task submission failed: {error_msg}",
                )

            logger.info(f"Task submitted successfully: taskid={result.get('taskid')}")
            return result

        except httpx.HTTPStatusError as e:
            logger.error(f"WiroAI API error: {e.response.status_code} - {e.response.text}")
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
                    logger.warning(f"Invalid task detail response (attempt {attempt + 1}/{max_attempts})")
                    await asyncio.sleep(poll_interval)
                    continue

                task = result["tasklist"][0]
                task_status = task.get("status", "")

                logger.info(f"Task {task_id} status: {task_status} (elapsed: {task.get('elapsedseconds', 0)}s)")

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
                logger.error(f"Error polling task status: {e.response.status_code} - {e.response.text}")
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

    async def generate_image(
        self,
        prompt: str,
        _negative_prompt: Optional[str] = None,
        width: int = 512,
        height: int = 512,
        _steps: int = 20,
        _seed: int = -1,
    ) -> Dict[str, Any]:
        """
        Generate an image using WiroAI API.

        Args:
            prompt: The text prompt describing the desired image
            _negative_prompt: Not supported by WiroAI (kept for API compatibility)
            width: Image width in pixels
            height: Image height in pixels
            _steps: Not supported by WiroAI (kept for API compatibility)
            _seed: Not supported by WiroAI (kept for API compatibility)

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
            # Calculate aspect ratio and resolution from dimensions
            aspect_ratio = self._calculate_aspect_ratio(width, height)
            resolution = self._determine_resolution(width, height)

            # Submit task
            submit_response = await self._submit_task(
                prompt=prompt,
                aspect_ratio=aspect_ratio,
                resolution=resolution,
            )

            task_id = submit_response.get("taskid")
            if not task_id:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="No task ID returned from WiroAI",
                )

            # Poll until completion
            task_result = await self._poll_task_status(task_id)

            logger.info(f"Image generation completed: {len(task_result.get('outputs', []))} outputs")
            return task_result

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error generating image with WiroAI: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error generating image with WiroAI",
            )

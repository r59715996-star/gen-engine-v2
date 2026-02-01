"""Kie AI provider implementation for all generation tasks."""

import io
import requests
from pathlib import Path
from PIL import Image
from typing import Tuple

from .base import GenerationProvider
from ..kie_api import create_kie_task, poll_kie_task_result
from ..kie_file_upload import upload_file_base64
from ..config import (
    KIE_AI_API_KEY,
    KIE_GEMINI_3_FLASH_BASE_URL,
    KIE_AI_TIMEOUT_SECONDS,
    VIDEO_WIDTH,
    VIDEO_HEIGHT,
    KIE_AI_GEMINI_TIMEOUT_SECONDS,
    KIE_AI_GEMINI_RETRIES,
    KIE_AI_GEMINI_BACKOFF_SECONDS,
)
import time
from requests.exceptions import ConnectionError, ReadTimeout


class KieAIProvider(GenerationProvider):
    """Kie AI provider implementation.

    Supports configurable models for each generation type:
    - Image generation (default: nano-banana-pro)
    - Script generation (default: gemini-3-flash)
    - Silent video generation (default: kling-2.6/image-to-video)
    - Audio video generation (default: kling-2.6/image-to-video)
    """

    def __init__(self, config: dict):
        """Initialize with model configuration.

        Args:
            config: Dictionary with model names:
                - image_model: Model for image generation
                - script_model: Model for script generation
                - video_silent_model: Model for silent videos
                - video_audio_model: Model for audio videos
                - image_cost: Cost per image (optional)
                - script_cost: Cost per script (optional)
                - video_silent_cost: Cost per silent video (optional)
                - video_audio_cost: Cost per audio video (optional)
        """
        self.image_model = config["image_model"]
        self.script_model = config["script_model"]
        self.video_silent_model = config["video_silent_model"]
        self.video_audio_model = config["video_audio_model"]

        # Store costs (allow overrides)
        self.image_cost = config.get("image_cost", 0.05)
        self.script_cost = config.get("script_cost", 0.00015)
        self.video_silent_cost = config.get("video_silent_cost", 0.79)
        self.video_audio_cost = config.get("video_audio_cost", 0.79)

    def generate_image(
        self,
        prompt: str,
        aspect_ratio: str = "9:16",
        resolution: str = "1K"
    ) -> Tuple[str, float]:
        """Generate image using Kie AI.

        Args:
            prompt: Text description for image generation
            aspect_ratio: Image aspect ratio (e.g., "9:16")
            resolution: Image resolution (e.g., "1K", "2K")

        Returns:
            Tuple of (image_url, cost)
        """
        # Create task
        task_id = create_kie_task(
            model=self.image_model,
            input_params={
                "prompt": prompt,
                "image_input": [],
                "aspect_ratio": aspect_ratio,
                "resolution": resolution,
                "output_format": "png",
            },
        )

        # Poll for completion
        result_urls = poll_kie_task_result(task_id, poll_interval=5, max_wait=120)
        image_url = result_urls[0]

        return image_url, self.image_cost

    def generate_script(
        self,
        prompt: str,
        temperature: float = 0.8
    ) -> Tuple[str, float]:
        """Generate script using Kie AI Gemini Flash.

        Args:
            prompt: Text prompt for script generation
            temperature: Sampling temperature (0.0-1.0)

        Returns:
            Tuple of (script_text, cost)
        """
        if not KIE_AI_API_KEY:
            raise RuntimeError("KIE_AI_API_KEY not found in environment variables")

        # Call Gemini with retry logic
        response = self._post_gemini_with_retry(
            payload={
                "model": self.script_model,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "temperature": temperature,
            }
        )

        if response.status_code != 200:
            raise RuntimeError(f"Kie AI script generation failed: {response.text}")

        result = response.json()
        script = result["choices"][0]["message"]["content"].strip()

        # Clean up formatting artifacts
        script = script.replace('"', '').replace("'", "'")

        return script, self.script_cost

    def generate_video(
        self,
        prompt: str,
        image_path: Path,
        audio: bool,
        duration: int = 10
    ) -> Tuple[str, float]:
        """Generate video using Kie AI Kling.

        Args:
            prompt: Text description for video generation
            image_path: Path to first frame image
            audio: True for audio video, False for silent
            duration: Video duration in seconds

        Returns:
            Tuple of (video_url, cost)
        """
        # Select model based on audio flag
        model = self.video_audio_model if audio else self.video_silent_model
        cost = self.video_audio_cost if audio else self.video_silent_cost

        # Upload first frame
        image_url = upload_file_base64(image_path, upload_path="images/frames")

        # Create video task
        task_id = create_kie_task(
            model=model,
            input_params={
                "prompt": prompt,
                "image_urls": [image_url],
                "sound": audio,
                "duration": str(duration),
            },
        )

        # Poll for completion
        result_urls = poll_kie_task_result(task_id, poll_interval=10, max_wait=600)
        video_url = result_urls[0]

        return video_url, cost

    def download_result(self, url: str, save_path: Path) -> Path:
        """Download generated asset from URL.

        Args:
            url: URL to download from
            save_path: Local path to save the file

        Returns:
            Path to the saved file
        """
        response = requests.get(url, timeout=KIE_AI_TIMEOUT_SECONDS)

        # Handle image files (resize if needed)
        if save_path.suffix.lower() in ['.png', '.jpg', '.jpeg', '.webp']:
            image = Image.open(io.BytesIO(response.content))

            # Ensure correct dimensions for video frames
            if image.size != (VIDEO_WIDTH, VIDEO_HEIGHT):
                image = image.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)

            image.save(save_path)
        else:
            # Handle video files
            with open(save_path, "wb") as f:
                f.write(response.content)

        return save_path

    def _post_gemini_with_retry(self, payload: dict) -> requests.Response:
        """Post to Gemini API with retry logic."""
        last_error = None
        for attempt in range(1, KIE_AI_GEMINI_RETRIES + 1):
            try:
                response = requests.post(
                    f"{KIE_GEMINI_3_FLASH_BASE_URL}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {KIE_AI_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                    timeout=KIE_AI_GEMINI_TIMEOUT_SECONDS,
                )
                last_error = None
                return response
            except (ReadTimeout, ConnectionError) as exc:
                last_error = exc
                if attempt < KIE_AI_GEMINI_RETRIES:
                    time.sleep(KIE_AI_GEMINI_BACKOFF_SECONDS * attempt)
                else:
                    raise RuntimeError("Kie AI Gemini request timed out") from exc

        raise RuntimeError("Kie AI Gemini request failed") from last_error

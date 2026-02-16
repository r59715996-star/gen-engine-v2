"""Replicate provider implementation for generation tasks."""

import io
import os
from pathlib import Path
from typing import Tuple, Any, Iterable

import replicate
from replicate.exceptions import ModelError
from PIL import Image

from .base import GenerationProvider
from ..config import VIDEO_WIDTH, VIDEO_HEIGHT, VIDEO_ASPECT_RATIO


class ReplicateProvider(GenerationProvider):
    """Replicate provider implementation.

    Supports configurable models for each generation type:
    - Image generation (default: google/nano-banana-pro)
    - Script generation (default: google/gemini-3-flash)
    - Silent video generation (default: google/veo-3.1-fast)
    - Audio video generation (default: google/veo-3.1-fast)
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
        self.image_cost = config.get("image_cost", 0.0)
        self.script_cost = config.get("script_cost", 0.0)
        self.video_silent_cost = config.get("video_silent_cost", 0.0)
        self.video_audio_cost = config.get("video_audio_cost", 0.0)

    def generate_image(
        self,
        prompt: str,
        aspect_ratio: str = "9:16",
        resolution: str = "1K"
    ) -> Tuple[Any, float]:
        """Generate image using Replicate."""
        self._ensure_api_token()

        try:
            output = replicate.run(
                self.image_model,
                input={
                    "prompt": prompt,
                    "image_input": [],
                    "aspect_ratio": aspect_ratio,
                    "resolution": resolution,
                    "output_format": "png",
                },
            )
        except ModelError as exc:
            raise RuntimeError(f"Replicate image generation failed: {exc}") from exc

        return output, self.image_cost

    def generate_script(
        self,
        prompt: str,
        temperature: float = 0.8
    ) -> Tuple[str, float]:
        """Generate script using Replicate."""
        self._ensure_api_token()

        try:
            output = replicate.run(
                self.script_model,
                input={
                    "prompt": prompt,
                    "temperature": temperature,
                    "images": [],
                    "videos": [],
                },
            )
        except ModelError as exc:
            raise RuntimeError(f"Replicate script generation failed: {exc}") from exc

        return self._coerce_text(output), self.script_cost

    def generate_video(
        self,
        prompt: str,
        image_path: Path,
        audio: bool,
        duration: int = 10
    ) -> Tuple[Any, float]:
        """Generate video using Replicate."""
        self._ensure_api_token()

        model = self.video_audio_model if audio else self.video_silent_model
        cost = self.video_audio_cost if audio else self.video_silent_cost
        duration = self._coerce_video_duration(duration)

        try:
            with open(image_path, "rb") as image_file:
                output = replicate.run(
                    model,
                    input={
                        "prompt": prompt,
                        "image": image_file,
                        "aspect_ratio": VIDEO_ASPECT_RATIO,
                        "duration": duration,
                        "resolution": "720p",
                    "generate_audio": audio,
                },
            )
        except ModelError as exc:
            raise RuntimeError(f"Replicate video generation failed: {exc}") from exc

        return output, cost

    def download_result(self, url: Any, save_path: Path) -> Path:
        """Download generated asset from Replicate output."""
        output = self._normalize_output(url)

        if self._is_file_output(output):
            return self._save_file_output(output, save_path)

        if isinstance(output, str):
            return self._download_from_url(output, save_path)

        raise RuntimeError(f"Unsupported Replicate output type: {type(output)}")

    def _ensure_api_token(self) -> None:
        if not os.getenv("REPLICATE_API_TOKEN"):
            raise RuntimeError("REPLICATE_API_TOKEN not found in environment variables")

    def _normalize_output(self, output: Any) -> Any:
        if isinstance(output, list):
            if not output:
                raise RuntimeError("Replicate returned empty output list")
            return output[0]
        return output

    def _is_file_output(self, output: Any) -> bool:
        return hasattr(output, "read") and hasattr(output, "__iter__") and not isinstance(output, (str, bytes))

    def _save_file_output(self, output: Any, save_path: Path) -> Path:
        if save_path.suffix.lower() in [".png", ".jpg", ".jpeg", ".webp"]:
            data = output.read()
            image = Image.open(io.BytesIO(data))
            if image.size != (VIDEO_WIDTH, VIDEO_HEIGHT):
                image = image.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
            image.save(save_path)
            return save_path

        with open(save_path, "wb") as f:
            for chunk in output:
                f.write(chunk)
        return save_path

    def _download_from_url(self, url: str, save_path: Path) -> Path:
        import requests

        response = requests.get(url, timeout=60)
        response.raise_for_status()

        if save_path.suffix.lower() in [".png", ".jpg", ".jpeg", ".webp"]:
            image = Image.open(io.BytesIO(response.content))
            if image.size != (VIDEO_WIDTH, VIDEO_HEIGHT):
                image = image.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)
            image.save(save_path)
            return save_path

        with open(save_path, "wb") as f:
            f.write(response.content)
        return save_path

    def _coerce_text(self, output: Any) -> str:
        if isinstance(output, str):
            return output.strip()
        if isinstance(output, list):
            return "".join(str(chunk) for chunk in output).strip()
        if isinstance(output, Iterable):
            return "".join(str(chunk) for chunk in output).strip()
        return str(output).strip()

    def _coerce_video_duration(self, duration: int) -> int:
        allowed = [4, 6, 8]
        if duration in allowed:
            return duration
        return min(allowed, key=lambda value: abs(value - duration))

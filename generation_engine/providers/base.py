"""Abstract base class for generation providers."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Tuple, Any


class GenerationProvider(ABC):
    """Abstract base class for generation providers.

    Providers implement four core generation capabilities:
    - Image generation (first frame)
    - Script generation (text for audio videos)
    - Video generation (both silent and audio)
    - Result downloading
    """

    @abstractmethod
    def generate_image(
        self,
        prompt: str,
        aspect_ratio: str = "9:16",
        resolution: str = "1K"
    ) -> Tuple[str, float]:
        """Generate image from prompt.

        Args:
            prompt: Text description for image generation
            aspect_ratio: Image aspect ratio (e.g., "9:16" for vertical)
            resolution: Image resolution (e.g., "1K", "2K")

        Returns:
            Tuple of (image_url, cost)
        """
        pass

    @abstractmethod
    def generate_script(
        self,
        prompt: str,
        temperature: float = 0.8
    ) -> Tuple[str, float]:
        """Generate script/text from prompt.

        Args:
            prompt: Text prompt for script generation
            temperature: Sampling temperature (0.0-1.0)

        Returns:
            Tuple of (script_text, cost)
        """
        pass

    @abstractmethod
    def generate_video(
        self,
        prompt: str,
        image_path: Path,
        audio: bool,
        duration: int = 10
    ) -> Tuple[str, float]:
        """Generate video from prompt and first frame.

        Args:
            prompt: Text description for video generation
            image_path: Path to first frame image
            audio: True for audio video, False for silent video
            duration: Video duration in seconds

        Returns:
            Tuple of (video_url, cost)
        """
        pass

    @abstractmethod
    def download_result(self, url: Any, save_path: Path) -> Path:
        """Download generated asset from URL or provider output.

        Args:
            url: URL string or provider-specific output handle
            save_path: Local path to save the file

        Returns:
            Path to the saved file
        """
        pass

"""Provider factory for generation services.

Provides a unified interface to different AI generation providers.
Currently supports:
- Kie AI (default)

Future providers can be added by implementing the GenerationProvider interface.
"""

import os
from typing import Optional
from .base import GenerationProvider
from .kie_ai import KieAIProvider
from .replicate import ReplicateProvider


def get_provider() -> GenerationProvider:
    """Get provider instance based on environment configuration.

    Configuration is read from environment variables:
    - GENERATION_PROVIDER: Provider name (default: "kie_ai")
    - IMAGE_MODEL: Model for image generation
    - SCRIPT_MODEL: Model for script generation
    - VIDEO_SILENT_MODEL: Model for silent videos
    - VIDEO_AUDIO_MODEL: Model for audio videos
    - IMAGE_COST: Cost per image (optional)
    - SCRIPT_COST: Cost per script (optional)
    - VIDEO_SILENT_COST: Cost per silent video (optional)
    - VIDEO_AUDIO_COST: Cost per audio video (optional)

    Returns:
        GenerationProvider instance configured from environment

    Raises:
        ValueError: If unknown provider is specified
        NotImplementedError: If specified provider is not yet implemented
    """
    provider_name = os.getenv("GENERATION_PROVIDER", "kie_ai")

    if provider_name == "kie_ai":
        config = {
            "image_model": os.getenv("IMAGE_MODEL", "nano-banana-pro"),
            "script_model": os.getenv("SCRIPT_MODEL", "gemini-3-flash"),
            "video_silent_model": os.getenv("VIDEO_SILENT_MODEL", "kling-2.6/image-to-video"),
            "video_audio_model": os.getenv("VIDEO_AUDIO_MODEL", "kling-2.6/image-to-video"),
        }

        # Add optional cost overrides
        if os.getenv("IMAGE_COST"):
            config["image_cost"] = float(os.getenv("IMAGE_COST"))
        if os.getenv("SCRIPT_COST"):
            config["script_cost"] = float(os.getenv("SCRIPT_COST"))
        if os.getenv("VIDEO_SILENT_COST"):
            config["video_silent_cost"] = float(os.getenv("VIDEO_SILENT_COST"))
        if os.getenv("VIDEO_AUDIO_COST"):
            config["video_audio_cost"] = float(os.getenv("VIDEO_AUDIO_COST"))

        return KieAIProvider(config)

    elif provider_name == "replicate":
        config = {
            "image_model": os.getenv("IMAGE_MODEL", "google/nano-banana-pro"),
            "script_model": os.getenv("SCRIPT_MODEL", "google/gemini-3-flash"),
            "video_silent_model": os.getenv("VIDEO_SILENT_MODEL", "google/veo-3.1-fast"),
            "video_audio_model": os.getenv("VIDEO_AUDIO_MODEL", "google/veo-3.1-fast"),
        }

        # Add optional cost overrides
        if os.getenv("IMAGE_COST"):
            config["image_cost"] = float(os.getenv("IMAGE_COST"))
        if os.getenv("SCRIPT_COST"):
            config["script_cost"] = float(os.getenv("SCRIPT_COST"))
        if os.getenv("VIDEO_SILENT_COST"):
            config["video_silent_cost"] = float(os.getenv("VIDEO_SILENT_COST"))
        if os.getenv("VIDEO_AUDIO_COST"):
            config["video_audio_cost"] = float(os.getenv("VIDEO_AUDIO_COST"))

        return ReplicateProvider(config)

    elif provider_name == "openai":
        # Future: OpenAIProvider implementation
        raise NotImplementedError("OpenAI provider not yet implemented")

    else:
        raise ValueError(f"Unknown provider: {provider_name}")


# Export base class and factory function
__all__ = ["GenerationProvider", "get_provider"]

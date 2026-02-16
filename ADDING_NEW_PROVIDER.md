# Guide: Adding a New Provider

This guide explains how to add a new generation provider (e.g., Replicate, OpenAI, Anthropic) to the gen-engine.

## Overview

The provider abstraction layer makes it easy to add new providers by implementing a standard interface. Each provider must implement four core methods:
- `generate_image(prompt, aspect_ratio, resolution)` → (url, cost)
- `generate_script(prompt, temperature)` → (text, cost)
- `generate_video(prompt, image_path, audio, duration)` → (url, cost)
- `download_result(url, save_path)` → path

## Step-by-Step Guide

### 1. Create Provider Implementation

Create a new file: `generation_engine/providers/your_provider.py`

```python
"""Your Provider implementation for generation tasks."""

from pathlib import Path
from typing import Tuple
import requests

from .base import GenerationProvider


class YourProvider(GenerationProvider):
    """Your Provider implementation.

    Supports configurable models for each generation type.
    """

    def __init__(self, config: dict):
        """Initialize with model configuration.

        Args:
            config: Dictionary with:
                - image_model: Model name for images
                - script_model: Model name for scripts
                - video_silent_model: Model name for silent videos
                - video_audio_model: Model name for audio videos
                - api_key: Your Provider API key
                - image_cost: Cost per image (optional)
                - script_cost: Cost per script (optional)
                - video_silent_cost: Cost per silent video (optional)
                - video_audio_cost: Cost per audio video (optional)
        """
        self.image_model = config["image_model"]
        self.script_model = config["script_model"]
        self.video_silent_model = config["video_silent_model"]
        self.video_audio_model = config["video_audio_model"]
        self.api_key = config["api_key"]

        # Store costs (allow overrides)
        self.image_cost = config.get("image_cost", 0.03)
        self.script_cost = config.get("script_cost", 0.01)
        self.video_silent_cost = config.get("video_silent_cost", 2.50)
        self.video_audio_cost = config.get("video_audio_cost", 2.50)

    def generate_image(
        self,
        prompt: str,
        aspect_ratio: str = "9:16",
        resolution: str = "1K"
    ) -> Tuple[str, float]:
        """Generate image using Your Provider.

        Args:
            prompt: Text description for image generation
            aspect_ratio: Image aspect ratio (e.g., "9:16")
            resolution: Image resolution (e.g., "1K", "2K")

        Returns:
            Tuple of (image_url, cost)
        """
        # TODO: Implement Your Provider image generation API call
        # Example:
        # response = requests.post(
        #     "https://api.yourprovider.com/v1/images",
        #     headers={"Authorization": f"Bearer {self.api_key}"},
        #     json={
        #         "model": self.image_model,
        #         "prompt": prompt,
        #         "aspect_ratio": aspect_ratio,
        #         "resolution": resolution,
        #     }
        # )
        # result = response.json()
        # return result["url"], self.image_cost

        raise NotImplementedError("Image generation not implemented")

    def generate_script(
        self,
        prompt: str,
        temperature: float = 0.8
    ) -> Tuple[str, float]:
        """Generate script using Your Provider.

        Args:
            prompt: Text prompt for script generation
            temperature: Sampling temperature (0.0-1.0)

        Returns:
            Tuple of (script_text, cost)
        """
        # TODO: Implement Your Provider script generation API call
        # Example:
        # response = requests.post(
        #     "https://api.yourprovider.com/v1/completions",
        #     headers={"Authorization": f"Bearer {self.api_key}"},
        #     json={
        #         "model": self.script_model,
        #         "prompt": prompt,
        #         "temperature": temperature,
        #     }
        # )
        # result = response.json()
        # return result["text"], self.script_cost

        raise NotImplementedError("Script generation not implemented")

    def generate_video(
        self,
        prompt: str,
        image_path: Path,
        audio: bool,
        duration: int = 10
    ) -> Tuple[str, float]:
        """Generate video using Your Provider.

        Args:
            prompt: Text description for video generation
            image_path: Path to first frame image
            audio: True for audio video, False for silent
            duration: Video duration in seconds

        Returns:
            Tuple of (video_url, cost)
        """
        # Select model and cost based on audio flag
        model = self.video_audio_model if audio else self.video_silent_model
        cost = self.video_audio_cost if audio else self.video_silent_cost

        # TODO: Implement Your Provider video generation API call
        # You may need to upload the image first
        # Example:
        # image_url = self._upload_image(image_path)
        # response = requests.post(
        #     "https://api.yourprovider.com/v1/videos",
        #     headers={"Authorization": f"Bearer {self.api_key}"},
        #     json={
        #         "model": model,
        #         "prompt": prompt,
        #         "image_url": image_url,
        #         "audio": audio,
        #         "duration": duration,
        #     }
        # )
        # result = response.json()
        # return result["url"], cost

        raise NotImplementedError("Video generation not implemented")

    def download_result(self, url: str, save_path: Path) -> Path:
        """Download generated asset from URL.

        Args:
            url: URL to download from
            save_path: Local path to save the file

        Returns:
            Path to the saved file
        """
        response = requests.get(url)

        # Handle images (resize if needed for video frames)
        if save_path.suffix.lower() in ['.png', '.jpg', '.jpeg', '.webp']:
            from PIL import Image
            import io
            from ..config import VIDEO_WIDTH, VIDEO_HEIGHT

            image = Image.open(io.BytesIO(response.content))

            # Ensure correct dimensions for video frames
            if image.size != (VIDEO_WIDTH, VIDEO_HEIGHT):
                image = image.resize(
                    (VIDEO_WIDTH, VIDEO_HEIGHT),
                    Image.Resampling.LANCZOS
                )

            image.save(save_path)
        else:
            # Handle videos or other files
            with open(save_path, "wb") as f:
                f.write(response.content)

        return save_path
```

### 2. Register Provider in Factory

Edit `generation_engine/providers/__init__.py`:

```python
from .your_provider import YourProvider  # Add import

def get_provider() -> GenerationProvider:
    """Get provider instance based on environment configuration."""
    provider_name = os.getenv("GENERATION_PROVIDER", "kie_ai")

    # ... existing kie_ai case ...

    elif provider_name == "your_provider":
        config = {
            "image_model": os.getenv("IMAGE_MODEL", "default-image-model"),
            "script_model": os.getenv("SCRIPT_MODEL", "default-script-model"),
            "video_silent_model": os.getenv("VIDEO_SILENT_MODEL", "default-video-model"),
            "video_audio_model": os.getenv("VIDEO_AUDIO_MODEL", "default-video-model"),
            "api_key": os.getenv("YOUR_PROVIDER_API_KEY"),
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

        return YourProvider(config)

    # ... rest of factory ...
```

### 3. Add Configuration to .env.example

Edit `.env.example`:

```bash
# ===== Your Provider Configuration =====
# YOUR_PROVIDER_API_KEY=your_api_key_here
# IMAGE_MODEL=your-image-model
# SCRIPT_MODEL=your-script-model
# VIDEO_SILENT_MODEL=your-video-model
# VIDEO_AUDIO_MODEL=your-video-model
```

### 4. Add Default Costs to config.py

Edit `generation_engine/config.py`:

```python
PROVIDER_COSTS = {
    "kie_ai": { ... },
    "replicate": { ... },
    "your_provider": {
        "image": float(os.getenv("IMAGE_COST", "0.03")),
        "script": float(os.getenv("SCRIPT_COST", "0.01")),
        "video_silent": float(os.getenv("VIDEO_SILENT_COST", "2.50")),
        "video_audio": float(os.getenv("VIDEO_AUDIO_COST", "2.50")),
    },
}
```

### 5. Test Your Provider

Create a test file `test_your_provider.py`:

```python
import os
os.environ["GENERATION_PROVIDER"] = "your_provider"
os.environ["YOUR_PROVIDER_API_KEY"] = "test_key"

from generation_engine.providers import get_provider

provider = get_provider()
print(f"Provider type: {type(provider).__name__}")
print(f"Image model: {provider.image_model}")
print(f"Script model: {provider.script_model}")

# Test interface
assert hasattr(provider, "generate_image")
assert hasattr(provider, "generate_script")
assert hasattr(provider, "generate_video")
assert hasattr(provider, "download_result")

print("✅ Provider loaded successfully!")
```

### 6. Update Documentation

Add your provider to `CLAUDE.md`:

```markdown
## API Provider Strategy

**Available Providers:**
- **Kie AI** (default): Nano Banana Pro, Gemini Flash 3.0, Kling 2.6
- **Replicate**: SDXL, Llama 3, Minimax Video
- **Your Provider**: [List your models here]
```

## Example: Replicate Provider

Here's a more complete example for Replicate:

```python
"""Replicate provider implementation."""

import replicate
from pathlib import Path
from typing import Tuple

from .base import GenerationProvider


class ReplicateProvider(GenerationProvider):
    def __init__(self, config: dict):
        self.image_model = config["image_model"]
        self.script_model = config["script_model"]
        self.video_silent_model = config["video_silent_model"]
        self.video_audio_model = config["video_audio_model"]

        # Initialize Replicate client
        self.client = replicate.Client(api_token=config["api_key"])

        self.image_cost = config.get("image_cost", 0.03)
        self.script_cost = config.get("script_cost", 0.01)
        self.video_silent_cost = config.get("video_silent_cost", 2.50)
        self.video_audio_cost = config.get("video_audio_cost", 2.50)

    def generate_image(self, prompt, aspect_ratio="9:16", resolution="1K"):
        output = self.client.run(
            self.image_model,
            input={
                "prompt": prompt,
                "aspect_ratio": aspect_ratio,
                "output_quality": 90,
            }
        )
        return output[0], self.image_cost

    def generate_script(self, prompt, temperature=0.8):
        output = self.client.run(
            self.script_model,
            input={
                "prompt": prompt,
                "temperature": temperature,
                "max_tokens": 200,
            }
        )
        return "".join(output), self.script_cost

    def generate_video(self, prompt, image_path, audio, duration=10):
        model = self.video_audio_model if audio else self.video_silent_model
        cost = self.video_audio_cost if audio else self.video_silent_cost

        with open(image_path, "rb") as f:
            output = self.client.run(
                model,
                input={
                    "prompt": prompt,
                    "image": f,
                    "duration": duration,
                    "audio": audio,
                }
            )

        return output, cost

    def download_result(self, url, save_path):
        # Replicate typically returns direct URLs
        import requests
        response = requests.get(url)

        with open(save_path, "wb") as f:
            f.write(response.content)

        return save_path
```

## Testing Checklist

Before committing your new provider:

- [ ] Provider implements all four required methods
- [ ] Provider loads correctly via factory
- [ ] Environment variables are read correctly
- [ ] Costs are tracked accurately
- [ ] Image generation works and saves correct format
- [ ] Script generation works and returns plain text
- [ ] Video generation works (both silent and audio)
- [ ] Download works for all asset types
- [ ] Updated `.env.example` with provider configuration
- [ ] Updated `CLAUDE.md` documentation
- [ ] Added provider to `PROVIDER_COSTS` in `config.py`
- [ ] Tested end-to-end with `python main.py generate ...`

## Common Pitfalls

1. **Image dimensions**: Make sure downloaded images are resized to 720x1280
2. **Async APIs**: Some providers use async/polling - handle in provider implementation
3. **File uploads**: Some APIs require uploading images separately before video generation
4. **Cost calculation**: Track costs per API call, not per model
5. **Error handling**: Add retries and proper error messages
6. **API rate limits**: Consider adding rate limiting logic if needed

## Getting Help

If you run into issues:
1. Check that all four methods are implemented
2. Verify environment variables are set correctly
3. Test each method independently before integration
4. Look at `KieAIProvider` as a reference implementation
5. Run `python test_provider_abstraction.py` to verify interface compliance

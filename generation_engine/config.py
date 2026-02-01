"""
Configuration and API settings for the generation engine.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# API Key (Kie AI only - provides all models)
KIE_AI_API_KEY = os.getenv("KIE_AI_API_KEY")

# Output directory
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "./output"))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

FRAMES_DIR = OUTPUT_DIR / "frames"
FRAMES_DIR.mkdir(exist_ok=True)

VIDEOS_DIR = OUTPUT_DIR / "videos"
VIDEOS_DIR.mkdir(exist_ok=True)

METADATA_DIR = OUTPUT_DIR / "metadata"
METADATA_DIR.mkdir(exist_ok=True)

# Video settings
VIDEO_DURATION_SECONDS = 10
VIDEO_WIDTH = 720
VIDEO_HEIGHT = 1280
VIDEO_ASPECT_RATIO = "9:16"

# Cost tracking (USD) - Legacy compatibility
# NOTE: These are kept for backward compatibility with existing code.
# New code should use provider-specific costs from get_provider().
COSTS = {
    "nano_banana_image": 0.05,  # Kie AI - Nano Banana Pro
    "gemini_flash_script": 0.00015,  # Kie AI - Gemini Flash 3.0
    "kling_video": 0.79,  # Kie AI - Kling 2.6
    "sora_video": 1.20,  # Kie AI - Sora 2 Pro
}

# Provider-specific cost structure (configurable via env vars)
PROVIDER_COSTS = {
    "kie_ai": {
        "image": float(os.getenv("IMAGE_COST", "0.05")),
        "script": float(os.getenv("SCRIPT_COST", "0.00015")),
        "video_silent": float(os.getenv("VIDEO_SILENT_COST", "0.79")),
        "video_audio": float(os.getenv("VIDEO_AUDIO_COST", "0.79")),
    },
    "replicate": {
        "image": float(os.getenv("IMAGE_COST", "0.03")),
        "script": float(os.getenv("SCRIPT_COST", "0.01")),
        "video_silent": float(os.getenv("VIDEO_SILENT_COST", "2.50")),
        "video_audio": float(os.getenv("VIDEO_AUDIO_COST", "2.50")),
    },
}


def get_cost(task_type: str) -> float:
    """Get cost for task type from current provider.

    Args:
        task_type: One of "image", "script", "video_silent", "video_audio"

    Returns:
        Cost in USD
    """
    provider = os.getenv("GENERATION_PROVIDER", "kie_ai")
    return PROVIDER_COSTS.get(provider, PROVIDER_COSTS["kie_ai"])[task_type]

# API endpoint
KIE_AI_BASE_URL = "https://api.kie.ai/api/v1"
KIE_FILE_UPLOAD_BASE_URL = "https://kieai.redpandaai.co"
KIE_GEMINI_3_FLASH_BASE_URL = "https://api.kie.ai/gemini-3-flash/v1"

# Network settings
KIE_AI_TIMEOUT_SECONDS = 30
KIE_AI_UPLOAD_TIMEOUT_SECONDS = 120
KIE_AI_UPLOAD_RETRIES = 3
KIE_AI_UPLOAD_BACKOFF_SECONDS = 2
KIE_AI_GEMINI_TIMEOUT_SECONDS = 120
KIE_AI_GEMINI_RETRIES = 3
KIE_AI_GEMINI_BACKOFF_SECONDS = 2
KIE_AI_TASK_INTERNAL_ERROR_RETRIES = 3
KIE_AI_TASK_INTERNAL_ERROR_BACKOFF_SECONDS = 10

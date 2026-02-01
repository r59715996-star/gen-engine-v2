"""
Generation Engine - Video content generation pipeline

All models provided by Kie AI:

Components:
- creative_spec: Generate video concepts (angle, persona, audio, accent)
- image_gen: Generate first frame images (Nano Banana Pro)
- script_gen: Generate dialogue scripts (Gemini Flash 3.0)
- video_gen: Generate final videos (Kling 2.6 / Sora 2 Pro)
- approval_gate: Human-in-the-loop review interface
"""

from .creative_spec import CreativeSpec, generate_creative_spec
from .image_gen import generate_first_frame
from .script_gen import generate_script
from .video_gen import generate_video
from .approval_gate import review_and_approve

__all__ = [
    "CreativeSpec",
    "generate_creative_spec",
    "generate_first_frame",
    "generate_script",
    "generate_video",
    "review_and_approve",
]

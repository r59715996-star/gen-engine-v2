"""
Video Generation

Generates final videos from first frame + script using Kie AI.
- Videos (silent or audio): Kling 2.6 via Kie AI
Incorporates official Sora 2 prompting guidelines for optimal results.
"""

import requests
from pathlib import Path

from .config import (
    VIDEOS_DIR,
    VIDEO_DURATION_SECONDS,
    COSTS,
    KIE_AI_TIMEOUT_SECONDS,
)
from .creative_spec import CreativeSpec
from .sora_guidelines import (
    get_camera_movement,
    get_lighting_setup,
    get_cinematography_style,
    format_dialogue_block,
    get_audio_cues,
    COLOR_PALETTES,
)
from .kie_api import create_kie_task, poll_kie_task_result
from .kie_file_upload import upload_file_base64


# =============================================================================
# VISUAL PROMPT TEMPLATES (for silent videos)
# =============================================================================

def build_visual_prompt(spec: CreativeSpec) -> str:
    """
    Build a visual-only prompt for silent video generation (Kling 2.6).

    Incorporates Sora 2 guidelines:
    - Precise camera/framing language
    - Specific lighting with color temperature
    - Granular action beats
    - One camera move + one subject action
    """

    persona = spec.persona
    gender_term = "woman" if persona.gender == "female" else "man"

    # Use Sora guidelines
    camera_movement = get_camera_movement(persona.energy_level)
    lighting = get_lighting_setup(persona.setting)
    cinematography = get_cinematography_style(persona.camera_style)
    audio = get_audio_cues(persona.setting, audio=False)

    # Color palette
    if persona.energy_level >= 7:
        colors = COLOR_PALETTES["vibrant_energy"][:3]
    else:
        colors = COLOR_PALETTES["warm_natural"][:3]

    color_string = ", ".join(colors)

    # Granular action beats (Sora guideline: be specific)
    if persona.energy_level <= 3:
        action = f"Person looks at {spec.product.name} on counter, picks it up slowly, examines label, then looks to camera with slight smile in final 2 seconds"
    elif persona.energy_level <= 6:
        action = f"Person reaches for {spec.product.name}, picks it up at 1-second mark, shows it to camera with natural gesture, holds steady for 3 seconds, then slight nod"
    else:
        action = f"Person grabs {spec.product.name} with energy, brings it to camera at 2-second mark, shows product with enthusiastic expression, slight bounce in final seconds"

    # Sora-style structured prompt
    prompt = f"""Wide establishing shot, eye level. {persona.age_band} year old {gender_term} in {persona.setting}.

CAMERA & FRAMING:
{cinematography}, 9:16 vertical portrait.
{camera_movement}.

LIGHTING:
{lighting}
Anchor colors: {color_string}.

ACTION (Granular):
{action}

STYLE:
Authentic smartphone UGC aesthetic, natural imperfections.
180° shutter, iPhone digital capture quality.

{audio}

Duration: {VIDEO_DURATION_SECONDS} seconds."""

    return prompt


def build_audio_prompt(spec: CreativeSpec, script: str) -> str:
    """
    Build prompt for audio video generation (Kling 2.6 with sound enabled).

    Incorporates Sora 2 guidelines:
    - Dialogue in dedicated block BELOW prose description
    - Precise camera and lighting terminology
    - Specific audio cues with LUFS levels
    - Granular motion beats
    - Color palette consistency
    """

    persona = spec.persona
    gender_term = "woman" if persona.gender == "female" else "man"

    # Use Sora guidelines
    camera_movement = get_camera_movement(persona.energy_level)
    lighting = get_lighting_setup(persona.setting)
    cinematography = get_cinematography_style(persona.camera_style)
    audio = get_audio_cues(persona.setting, audio=True)

    # Color palette
    if persona.energy_level >= 7:
        colors = COLOR_PALETTES["vibrant_energy"][:3]
    elif persona.credibility_type == "expert":
        colors = COLOR_PALETTES["cool_modern"][:3]
    else:
        colors = COLOR_PALETTES["warm_natural"][:3]

    color_string = ", ".join(colors)

    # Speaking style and gestures (granular)
    if persona.energy_level <= 3:
        motion = "Minimal hand gestures, maintains steady eye contact, slight head nods for emphasis. Calm, measured delivery."
    elif persona.energy_level <= 6:
        motion = "Natural conversational hand gestures, occasional glances away and back to camera. Relaxed, authentic delivery."
    else:
        motion = "Expressive hand gestures emphasizing key words, animated facial expressions, slight body lean-ins for energy. Enthusiastic delivery."

    # Facial expression progression (Sora guideline: specify emotions)
    expressions = get_expression_progression(spec.angle, persona.energy_level)

    # Sora-style structured prompt with dialogue block
    prompt = f"""Wide establishing shot, eye level. {persona.age_band} year old {gender_term} speaking to camera in {persona.setting}.

CAMERA & FRAMING:
{cinematography}, 9:16 vertical portrait.
{camera_movement} during key emotional beats.

LIGHTING:
{lighting}
Anchor colors: {color_string}.

SUBJECT MOTION (Granular):
{motion}

FACIAL EXPRESSIONS:
{expressions}

{format_dialogue_block(script, "Creator")}

ACCENT & DELIVERY:
{spec.accent or 'general American'} accent.
Natural speech patterns, authentic conversational tone.
Pacing: ~3 words per second (matches {VIDEO_DURATION_SECONDS}s duration).

{audio}

STYLE:
Authentic smartphone UGC aesthetic.
iPhone digital capture, 180° shutter.
Shallow depth of field, natural bokeh background.

Duration: {VIDEO_DURATION_SECONDS} seconds."""

    return prompt


def get_expression_progression(angle: str, energy_level: int) -> str:
    """Generate facial expression progression based on angle and energy."""

    # Map angles to emotional arcs
    expression_map = {
        "objection_handling_comment": "skeptical (0-2s) → thoughtful (3-5s) → confident (6-9s) → warm smile (10-12s)",
        "personal_experience_transformation": "concerned (0-2s) → hopeful (3-5s) → relieved (6-9s) → genuinely happy (10-12s)",
        "personal_experience_discovery": "curious (0-2s) → surprised (3-5s) → excited (6-9s) → enthusiastic (10-12s)",
        "product_demo_howto": "friendly (0-2s) → focused (3-7s) → satisfied (8-12s)",
        "social_proof_everyone": "knowing smile (0-2s) → excited (3-7s) → confident (8-12s)",
        "authority_secret": "serious (0-2s) → revealing (3-7s) → reassuring smile (8-12s)",
    }

    base_expression = expression_map.get(angle, "natural progression from engaged to satisfied")

    # Adjust intensity based on energy
    if energy_level >= 8:
        return f"{base_expression} (amplified, energetic micro-expressions)"
    elif energy_level <= 3:
        return f"{base_expression} (subtle, understated)"
    else:
        return base_expression


# =============================================================================
# KLING VIDEO GENERATION (Silent) - Kie AI
# =============================================================================

def generate_kling_video(
    spec: CreativeSpec,
    first_frame_path: Path,
    save_path: Path = None,
    sound: bool = False,
    prompt_override: str | None = None,
) -> tuple[Path, float]:
    """
    Generate a video using Kling 2.6 via Kie AI.

    Args:
        spec: Creative spec (should have audio=False)
        first_frame_path: Path to the first frame image
        save_path: Optional output path
        sound: Whether to enable audio generation
        prompt_override: Optional prompt override

    Returns:
        Tuple of (video path, cost in USD)
    """

    image_url = upload_file_base64(first_frame_path, upload_path="images/frames")
    prompt = prompt_override or build_visual_prompt(spec)

    # Create Kie AI video generation task
    task_id = create_kie_task(
        model="kling-2.6/image-to-video",
        input_params={
            "prompt": prompt,
            "image_urls": [image_url],
            "sound": sound,
            "duration": str(VIDEO_DURATION_SECONDS),
        },
    )

    # Poll for completion
    result_urls = poll_kie_task_result(task_id, poll_interval=10, max_wait=600)
    video_url = result_urls[0]

    # Download video
    if save_path is None:
        save_path = VIDEOS_DIR / f"{spec.spec_id}.mp4"

    video_response = requests.get(video_url, timeout=KIE_AI_TIMEOUT_SECONDS)
    with open(save_path, "wb") as f:
        f.write(video_response.content)

    cost = COSTS["kling_video"]

    return save_path, cost


# =============================================================================
# UNIFIED INTERFACE
# =============================================================================

def generate_video(
    spec: CreativeSpec,
    first_frame_path: Path,
    script: str = None,
    save_path: Path = None,
) -> tuple[Path, float]:
    """
    Generate video based on creative spec using Kie AI.

    Automatically selects Kling 2.6 (silent or audio) based on spec.audio flag.

    Args:
        spec: The creative spec
        first_frame_path: Path to first frame image
        script: Dialogue script (required if spec.audio=True)
        save_path: Optional output path

    Returns:
        Tuple of (video path, cost in USD)
    """

    if spec.audio:
        if not script:
            raise ValueError("Script is required for audio videos")
        # Kling 2.6 (audio video)
        prompt = build_audio_prompt(spec, script)
        return generate_kling_video(
            spec,
            first_frame_path,
            save_path,
            sound=True,
            prompt_override=prompt,
        )

    # Kling 2.6 (silent video)
    return generate_kling_video(spec, first_frame_path, save_path)


def get_video_prompt_preview(spec: CreativeSpec, script: str = None) -> str:
    """
    Get a preview of the video generation prompt without generating.

    Useful for review in the approval gate.
    Incorporates Sora 2 guidelines for optimal prompt structure.
    """
    if spec.audio and script:
        return build_audio_prompt(spec, script)
    return build_visual_prompt(spec)

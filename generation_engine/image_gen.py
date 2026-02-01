"""
First Frame Image Generation

Generates the opening frame for video generation using Kie AI (Nano Banana Pro).
Decomposes TikTok video elements for maximum control.
Incorporates Sora 2 cinematography guidelines for consistency.
"""

import requests
from pathlib import Path
from PIL import Image
import io

from .config import (
    FRAMES_DIR,
    VIDEO_WIDTH,
    VIDEO_HEIGHT,
    COSTS,
    VIDEO_ASPECT_RATIO,
    KIE_AI_TIMEOUT_SECONDS,
)
from .creative_spec import CreativeSpec
from .sora_guidelines import (
    get_lighting_setup,
    get_cinematography_style,
    COLOR_PALETTES,
)
from .kie_api import create_kie_task, poll_kie_task_result


# =============================================================================
# PROMPT TEMPLATES
# =============================================================================

# Mapping of settings to detailed descriptions
SETTING_DESCRIPTIONS = {
    "home_kitchen": "bright modern home kitchen with natural window light, white countertops, plants visible",
    "living_room": "cozy living room with natural light, modern furniture, soft neutral tones",
    "home_office": "home office with desk and monitor in background, natural lighting from window",
    "home_gym": "home gym corner with yoga mat and dumbbells visible, bright lighting",
    "bright_apartment": "bright minimalist apartment with lots of natural light, clean modern aesthetic",
    "yoga_studio": "peaceful yoga studio with wooden floors and soft natural light",
    "outdoor": "outdoor setting, natural daylight, blurred greenery in background",
    "modern_office": "modern office environment with glass walls and professional decor",
    "garage": "home garage workshop area, practical setting with tools visible",
    "backyard": "backyard patio area with outdoor furniture, natural daylight",
    "apartment_living_room": "apartment living room with city view, modern decor",
}

# Mapping of energy levels to facial expressions
ENERGY_TO_EXPRESSION = {
    1: "calm and measured expression",
    2: "relaxed neutral expression",
    3: "slightly interested expression",
    4: "attentive focused expression",
    5: "engaged curious expression",
    6: "friendly approachable expression",
    7: "warm enthusiastic expression",
    8: "excited happy expression",
    9: "very energetic bright smile",
    10: "extremely enthusiastic beaming expression",
}

# Camera style descriptions
CAMERA_STYLE_DESCRIPTIONS = {
    "handheld_selfie": "handheld selfie angle, slightly off-center, authentic smartphone quality",
    "tripod": "steady tripod shot, centered composition, clean framing",
    "handheld_shaky": "shaky handheld footage look, authentic raw feel",
}


def build_image_prompt(spec: CreativeSpec) -> str:
    """
    Build a detailed image generation prompt from a creative spec.

    Incorporates Sora 2 cinematography guidelines:
    - Precise camera & framing terminology
    - Specific lighting quality and color
    - Professional cinematography language
    - Color palette consistency
    """

    persona = spec.persona

    # Get Sora-aligned descriptions
    setting_desc = SETTING_DESCRIPTIONS.get(
        persona.setting,
        f"{persona.setting} environment"
    )
    expression = ENERGY_TO_EXPRESSION.get(
        persona.energy_level,
        "neutral expression"
    )

    # Use Sora guidelines for cinematography
    cinematography = get_cinematography_style(persona.camera_style)
    lighting = get_lighting_setup(persona.setting)

    # Select color palette based on persona energy
    if persona.energy_level >= 7:
        colors = COLOR_PALETTES["vibrant_energy"]
    elif persona.credibility_type == "expert":
        colors = COLOR_PALETTES["cool_modern"]
    else:
        colors = COLOR_PALETTES["warm_natural"]

    color_palette = ", ".join(colors[:3])

    # Build gender/age description
    gender_term = "woman" if persona.gender == "female" else "man"

    # Product placement with specific framing
    product_placement = ""
    if spec.product.name:
        product_placement = f"holding {spec.product.name} at chest level in right hand, product in focus, "

    # Sora-style prompt: precise camera, lighting, and framing
    prompt = f"""Wide establishing shot, eye level. A {persona.age_band} year old {gender_term} with {expression}.

CAMERA & FRAMING:
{cinematography}. Vertical 9:16 portrait.
Arm’s-length front-facing smartphone selfie.
Slightly off-center framing with mild handheld tilt.
Static shot, no cinematic camera movement.
Subtle natural vignette from phone lens.

LIGHTING:
{lighting}. Ambient household lighting only.
No key light, no fill light, no rim light.
Color palette: {color_palette}. Slightly warm auto white balance.

SUBJECT:
Looking directly into the phone camera.
{product_placement} held casually, not presented.
Relaxed posture, shoulders not squared.
Natural facial asymmetry, expression mid-thought.
Authentic everyday smartphone selfie.

BACKGROUND:
{setting_desc}.
Real domestic environment, not staged.
Background softly blurred from phone depth,
with mild edge haloing and imperfect separation.
Practical elements visible but unfocused.

IMAGE CHARACTERISTICS:
Front-facing smartphone camera optics.
Mild wide-angle distortion and edge stretch.
Slight digital noise in midtones.
Minor exposure inconsistency and focus falloff.
No artificial sharpening or beauty processing.

STYLE:
Casual, imperfect, unpolished.
Looks like a spontaneous phone photo taken at home.
Natural skin texture with visible pores and fine lines.
Subtle skin redness and micro-blemishes allowed.

NEGATIVE CONSTRAINTS (IMPORTANT):
NO studio lighting
NO beauty lighting
NO professional photography
NO influencer or ad poses
NO symmetrical framing
NO over-smoothed skin
NO stock-photo aesthetic
NO brand-forward composition
"""

    return prompt


def generate_first_frame(
    spec: CreativeSpec,
    save_path: Path = None,
) -> tuple[Path, float]:
    """
    Generate the first frame image using Kie AI (Nano Banana Pro).

    Args:
        spec: The creative spec defining the video concept
        save_path: Optional path to save the image

    Returns:
        Tuple of (path to saved image, cost in USD)
    """

    prompt = build_image_prompt(spec)

    # Create Kie AI image generation task
    task_id = create_kie_task(
        model="nano-banana-pro",
        input_params={
            "prompt": prompt,
            "image_input": [],
            "aspect_ratio": VIDEO_ASPECT_RATIO,
            "resolution": "1K",
            "output_format": "png",
        },
    )

    # Poll for completion
    result_urls = poll_kie_task_result(task_id, poll_interval=5, max_wait=120)
    image_url = result_urls[0]

    # Download image
    img_response = requests.get(image_url, timeout=KIE_AI_TIMEOUT_SECONDS)
    image = Image.open(io.BytesIO(img_response.content))

    # Ensure correct dimensions
    if image.size != (VIDEO_WIDTH, VIDEO_HEIGHT):
        image = image.resize((VIDEO_WIDTH, VIDEO_HEIGHT), Image.Resampling.LANCZOS)

    # Save image
    if save_path is None:
        save_path = FRAMES_DIR / f"{spec.spec_id}.png"

    image.save(save_path, "PNG")

    cost = COSTS["nano_banana_image"]

    return save_path, cost


def get_prompt_preview(spec: CreativeSpec) -> str:
    """
    Get a preview of the image generation prompt without generating.
    Useful for review before committing to generation.
    """
    return build_image_prompt(spec)

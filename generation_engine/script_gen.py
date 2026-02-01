"""
Script Generation for Audio Videos

Generates natural-sounding, conversion-optimized dialogue using Gemini Flash 3.0 via Kie AI.
Scripts are structured for 12-second TikTok videos.
"""

import time
import requests
from requests.exceptions import ConnectionError, ReadTimeout

from .config import (
    KIE_AI_API_KEY,
    KIE_GEMINI_3_FLASH_BASE_URL,
    COSTS,
    KIE_AI_GEMINI_TIMEOUT_SECONDS,
    KIE_AI_GEMINI_RETRIES,
    KIE_AI_GEMINI_BACKOFF_SECONDS,
)
from .creative_spec import CreativeSpec


# =============================================================================
# SCRIPT TEMPLATES BY ANGLE
# =============================================================================

SCRIPT_SYSTEM_PROMPT = """You are writing a 10-second UGC TikTok script.

RULES:
- Exactly 25-35 words (10 seconds when spoken naturally)
- Conversational, authentic language (NO marketing speak)
- Hook in first 2 seconds (MUST stop the scroll)
- One clear benefit or story point
- Natural speech patterns (contractions, pauses, filler words like "honestly", "literally")
- End with soft CTA or relatable statement (NOT "link in bio" every time)
- Match the persona's energy level and credibility type

STRUCTURE:
- [0-2s] Hook (attention grabber)
- [3-6s] Core message (benefit, story, or objection handling)
- [7-10s] Payoff (social proof, CTA, or relatable ending)

OUTPUT: Plain text script only. No formatting, no stage directions, no timestamps."""


ANGLE_SPECIFIC_GUIDANCE = {
    "objection_handling_comment": """
ANGLE: Responding to a skeptical comment
STYLE: Start with the objection, then pivot to personal proof
EXAMPLE HOOKS: "Wait, you think X doesn't work?", "Someone commented saying X..."
TONE: Confident but not defensive, relatable""",

    "personal_experience_transformation": """
ANGLE: Personal before/after story
STYLE: Start with the pain point, end with the transformation
EXAMPLE HOOKS: "I used to...", "Three months ago I was..."
TONE: Vulnerable then triumphant""",

    "personal_experience_discovery": """
ANGLE: How I discovered this product
STYLE: Story of discovery, focus on the moment of realization
EXAMPLE HOOKS: "I found this and...", "My friend told me about..."
TONE: Excited, genuine surprise""",

    "product_demo_howto": """
ANGLE: Quick tutorial/demonstration
STYLE: Simple, practical, focus on ease of use
EXAMPLE HOOKS: "Here's how I...", "It's literally this easy..."
TONE: Helpful, casual""",

    "social_proof_everyone": """
ANGLE: Leveraging popularity/virality
STYLE: Reference to others using it, FOMO element
EXAMPLE HOOKS: "Everyone's been asking...", "I finally tried what everyone's talking about..."
TONE: Excited, in-the-know""",

    "authority_secret": """
ANGLE: Expert knowledge reveal
STYLE: Sharing insider knowledge, positioned as helpful tip
EXAMPLE HOOKS: "Here's what most people don't know...", "No one talks about this but..."
TONE: Knowledgeable, sharing a secret""",
}


def build_script_prompt(spec: CreativeSpec) -> str:
    """Build the complete prompt for script generation."""

    persona = spec.persona
    product = spec.product

    # Get angle-specific guidance
    angle_guidance = ANGLE_SPECIFIC_GUIDANCE.get(
        spec.angle,
        "ANGLE: General product testimonial\nTONE: Authentic and relatable"
    )

    # Build persona description
    energy_desc = "calm" if persona.energy_level < 4 else "moderate" if persona.energy_level < 7 else "high"

    prompt = f"""{SCRIPT_SYSTEM_PROMPT}

---

{angle_guidance}

---

PERSONA:
- Age: {persona.age_band}
- Gender: {persona.gender}
- Energy: {energy_desc} ({persona.energy_level}/10)
- Credibility: {persona.credibility_type} (relatable {persona.credibility_type})
- Description: {persona.description}

PRODUCT:
- Name: {product.name}
- Category: {product.category}
- Benefits: {', '.join(product.benefits) if product.benefits else 'General wellness benefits'}

ACCENT/DIALECT: {spec.accent or 'general_american'} (write naturally for this accent)

---

Write the 10-second script now:"""

    return prompt


def generate_script(spec: CreativeSpec) -> tuple[str, float]:
    """
    Generate a dialogue script for an audio video using Kie AI (Gemini Flash 3.0).

    Args:
        spec: The creative spec (must have audio=True)

    Returns:
        Tuple of (script text, cost in USD)

    Raises:
        ValueError: If spec.audio is False
        RuntimeError: If Kie AI API key is missing or API call fails
    """

    if not spec.audio:
        raise ValueError("Script generation only applies to audio videos (spec.audio=True)")

    if not KIE_AI_API_KEY:
        raise RuntimeError("KIE_AI_API_KEY not found in environment variables")

    prompt = build_script_prompt(spec)

    # Call Kie AI Gemini Flash 3.0
    response = _post_gemini_with_retry(
        payload={
            "model": "gemini-3-flash",
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.8,
        }
    )

    if response.status_code != 200:
        raise RuntimeError(f"Kie AI script generation failed: {response.text}")

    result = response.json()
    script = result["choices"][0]["message"]["content"].strip()

    # Clean up any formatting artifacts
    script = script.replace('"', '').replace("'", "'")

    cost = COSTS["gemini_flash_script"]

    return script, cost


def generate_script_variants(spec: CreativeSpec, count: int = 3) -> list[tuple[str, float]]:
    """
    Generate multiple script variants for A/B testing using Kie AI.

    Args:
        spec: The creative spec
        count: Number of variants to generate

    Returns:
        List of (script, cost) tuples
    """

    if not KIE_AI_API_KEY:
        raise RuntimeError("KIE_AI_API_KEY not found in environment variables")

    prompt = build_script_prompt(spec)
    prompt += f"\n\nGenerate {count} different variations of this script, separated by '---'."

    response = _post_gemini_with_retry(
        payload={
            "model": "gemini-3-flash",
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.9,
        }
    )

    if response.status_code != 200:
        raise RuntimeError(f"Kie AI script generation failed: {response.text}")

    result = response.json()
    text = result["choices"][0]["message"]["content"].strip()

    # Split variants
    variants = text.split("---")
    variants = [v.strip() for v in variants if v.strip()]

    cost_per_variant = COSTS["gemini_flash_script"]
    total_cost = cost_per_variant * 1.5  # Slightly more tokens for multiple variants

    return [(v, total_cost / len(variants)) for v in variants[:count]]


def get_script_prompt_preview(spec: CreativeSpec) -> str:
    """
    Get a preview of the script generation prompt without generating.
    Useful for debugging prompt quality.
    """
    return build_script_prompt(spec)


def _post_gemini_with_retry(payload: dict) -> requests.Response:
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

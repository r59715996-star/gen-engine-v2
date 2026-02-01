"""
Script Generation for Audio Videos

Generates natural-sounding, conversion-optimized dialogue using configured provider.
Scripts are structured for 12-second TikTok videos.
"""

from .creative_spec import CreativeSpec
from .providers import get_provider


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
    Generate a dialogue script for an audio video using configured provider.

    Args:
        spec: The creative spec (must have audio=True)

    Returns:
        Tuple of (script text, cost in USD)

    Raises:
        ValueError: If spec.audio is False
        RuntimeError: If API call fails
    """

    if not spec.audio:
        raise ValueError("Script generation only applies to audio videos (spec.audio=True)")

    prompt = build_script_prompt(spec)

    # Use provider abstraction
    provider = get_provider()
    script, cost = provider.generate_script(
        prompt=prompt,
        temperature=0.8
    )

    return script, cost


def generate_script_variants(spec: CreativeSpec, count: int = 3) -> list[tuple[str, float]]:
    """
    Generate multiple script variants for A/B testing using configured provider.

    Args:
        spec: The creative spec
        count: Number of variants to generate

    Returns:
        List of (script, cost) tuples
    """

    prompt = build_script_prompt(spec)
    prompt += f"\n\nGenerate {count} different variations of this script, separated by '---'."

    # Use provider abstraction
    provider = get_provider()
    text, base_cost = provider.generate_script(
        prompt=prompt,
        temperature=0.9
    )

    # Split variants
    variants = text.split("---")
    variants = [v.strip() for v in variants if v.strip()]

    # Adjust cost for multiple variants (slightly more tokens)
    total_cost = base_cost * 1.5

    return [(v, total_cost / len(variants)) for v in variants[:count]]


def get_script_prompt_preview(spec: CreativeSpec) -> str:
    """
    Get a preview of the script generation prompt without generating.
    Useful for debugging prompt quality.
    """
    return build_script_prompt(spec)

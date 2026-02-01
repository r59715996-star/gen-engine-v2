"""
Creative Spec Generation

Generates the "DNA" of a video: angle, persona, audio flag, accent.
Uses hardcoded templates for MVP (will integrate Kalodata taxonomy later).
"""

import uuid
import random
from dataclasses import dataclass, field, asdict
from typing import Optional
from datetime import datetime


# =============================================================================
# ANGLE TEMPLATES (Video type/format)
# =============================================================================

ANGLE_TEMPLATES = {
    "objection_handling_comment": {
        "name": "Objection Handling (Comment Reply)",
        "description": "Addressing a skeptical TikTok comment",
        "hook_template": "Wait, you think {objection}?",
        "best_for": ["audio"],
    },
    "personal_experience_transformation": {
        "name": "Personal Experience (Transformation)",
        "description": "First-person story about before/after",
        "hook_template": "I used to {pain_point}.",
        "best_for": ["audio"],
    },
    "personal_experience_discovery": {
        "name": "Personal Experience (Discovery)",
        "description": "How I found this product",
        "hook_template": "I found this and it changed everything.",
        "best_for": ["audio"],
    },
    "product_demo_before_after": {
        "name": "Product Demo (Before/After)",
        "description": "Visual transformation showing product effect",
        "hook_template": None,  # Visual hook, no dialogue needed
        "best_for": ["silent"],
    },
    "product_demo_howto": {
        "name": "Product Demo (How-To)",
        "description": "Tutorial showing product usage",
        "hook_template": "Here's how I use {product}.",
        "best_for": ["silent", "audio"],
    },
    "social_proof_everyone": {
        "name": "Social Proof (Everyone's Talking)",
        "description": "Leveraging popularity/virality",
        "hook_template": "Everyone's been asking about this.",
        "best_for": ["audio"],
    },
    "authority_secret": {
        "name": "Authority (The Secret)",
        "description": "Expert knowledge reveal",
        "hook_template": "Here's what most people don't know about {topic}.",
        "best_for": ["audio"],
    },
}


# =============================================================================
# PERSONA ARCHETYPES
# =============================================================================

PERSONA_ARCHETYPES = {
    "fit_mom_enthusiast": {
        "age_band": "25-34",
        "gender": "female",
        "energy_level": 8,
        "credibility_type": "peer",
        "description": "Relatable mom who's into fitness and wellness",
        "settings": ["home_kitchen", "living_room", "home_gym"],
    },
    "young_professional_skeptic": {
        "age_band": "25-34",
        "gender": "male",
        "energy_level": 5,
        "credibility_type": "peer",
        "description": "Initially skeptical professional who was converted",
        "settings": ["home_office", "apartment_living_room"],
    },
    "wellness_enthusiast": {
        "age_band": "18-24",
        "gender": "female",
        "energy_level": 9,
        "credibility_type": "aspirational",
        "description": "High-energy wellness influencer type",
        "settings": ["bright_apartment", "yoga_studio", "outdoor"],
    },
    "practical_dad": {
        "age_band": "35-44",
        "gender": "male",
        "energy_level": 6,
        "credibility_type": "peer",
        "description": "No-nonsense dad who values what works",
        "settings": ["home_kitchen", "garage", "backyard"],
    },
    "health_conscious_professional": {
        "age_band": "35-44",
        "gender": "female",
        "energy_level": 7,
        "credibility_type": "expert",
        "description": "Professional woman who prioritizes health",
        "settings": ["modern_office", "home_office", "kitchen"],
    },
}


# =============================================================================
# ACCENT OPTIONS
# =============================================================================

ACCENT_OPTIONS = [
    "general_american",
    "southern_american",
    "california",
    "new_york",
    "british_rp",
    "australian",
]


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class Persona:
    """Represents the character delivering the video message."""
    persona_id: str
    age_band: str
    gender: str
    energy_level: int  # 1-10
    credibility_type: str  # peer, expert, aspirational
    description: str
    setting: str
    lighting: str = "natural"
    camera_style: str = "handheld_selfie"


@dataclass
class Product:
    """Product being promoted in the video."""
    product_id: str
    name: str
    category: str
    image_url: Optional[str] = None
    benefits: list = field(default_factory=list)
    objections: list = field(default_factory=list)


@dataclass
class CreativeSpec:
    """
    The complete "DNA" of a video.

    This is the input to the generation pipeline and the unit of learning
    for the Control Plane.
    """
    spec_id: str
    angle: str
    angle_name: str
    persona: Persona
    audio: bool
    accent: Optional[str]  # None if audio=False
    product: Product
    hook_template: Optional[str]
    generated_at: str
    taxonomy_version: str = "v1.0-hardcoded"

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "spec_id": self.spec_id,
            "angle": self.angle,
            "angle_name": self.angle_name,
            "persona": asdict(self.persona),
            "audio": self.audio,
            "accent": self.accent,
            "product": asdict(self.product),
            "hook_template": self.hook_template,
            "generated_at": self.generated_at,
            "taxonomy_version": self.taxonomy_version,
        }


# =============================================================================
# GENERATION LOGIC
# =============================================================================

def generate_creative_spec(
    product: Product,
    force_audio: Optional[bool] = None,
    force_angle: Optional[str] = None,
    force_persona: Optional[str] = None,
) -> CreativeSpec:
    """
    Generate a creative spec for a product.

    Uses random selection from hardcoded templates by default.
    Override with force_* parameters for testing specific combinations.

    Args:
        product: The product to create a video for
        force_audio: Override audio flag (True/False)
        force_angle: Force specific angle key
        force_persona: Force specific persona key

    Returns:
        CreativeSpec ready for image/script generation
    """

    # Decide audio (50/50 split by default)
    audio = force_audio if force_audio is not None else random.choice([True, False])

    # Select angle (filter by audio preference)
    if force_angle:
        angle_key = force_angle
    else:
        suitable_angles = [
            key for key, template in ANGLE_TEMPLATES.items()
            if ("audio" if audio else "silent") in template["best_for"]
        ]
        angle_key = random.choice(suitable_angles)

    angle_template = ANGLE_TEMPLATES[angle_key]

    # Select persona
    if force_persona:
        persona_key = force_persona
    else:
        persona_key = random.choice(list(PERSONA_ARCHETYPES.keys()))

    persona_data = PERSONA_ARCHETYPES[persona_key]

    # Build persona object
    persona = Persona(
        persona_id=persona_key,
        age_band=persona_data["age_band"],
        gender=persona_data["gender"],
        energy_level=persona_data["energy_level"],
        credibility_type=persona_data["credibility_type"],
        description=persona_data["description"],
        setting=random.choice(persona_data["settings"]),
    )

    # Select accent (only for audio videos)
    accent = random.choice(ACCENT_OPTIONS) if audio else None

    # Build creative spec
    spec = CreativeSpec(
        spec_id=str(uuid.uuid4()),
        angle=angle_key,
        angle_name=angle_template["name"],
        persona=persona,
        audio=audio,
        accent=accent,
        product=product,
        hook_template=angle_template["hook_template"],
        generated_at=datetime.utcnow().isoformat() + "Z",
    )

    return spec


def list_angles() -> list[str]:
    """List all available angle templates."""
    return list(ANGLE_TEMPLATES.keys())


def list_personas() -> list[str]:
    """List all available persona archetypes."""
    return list(PERSONA_ARCHETYPES.keys())

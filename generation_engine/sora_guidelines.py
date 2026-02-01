"""
Official Sora 2 Prompting Guidelines

Based on OpenAI Cookbook (Jan 2026)
Source: https://cookbook.openai.com/examples/sora/sora2_prompting_guide
"""

SORA_BEST_PRACTICES = """
SORA 2 PROMPTING GUIDELINES (Official OpenAI)

## Camera & Framing
- Describe shots precisely: "wide establishing shot, eye level" (not vague)
- Keep movement simple: "slowly tilting camera" or "handheld ENG camera"
- Avoid complex multi-axis moves
- One clear camera move per shot

## Lighting Strategy
- Specify quality AND color together
- Example: "soft window light with warm lamp fill, cool rim from hallway"
- NOT: "brightly lit room" (too vague)
- Name 3-5 anchor colors to maintain consistency

## Cinematography Terminology
Use professional language:
- "anamorphic 2.0x lens, shallow DOF, volumetric light"
- "180° shutter; digital capture emulating 65 mm photochemical"
- "handheld ENG camera" (electronic news gathering style)
- Reference specific film stocks or digital sensors

## Motion & Timing
- Keep action beats granular and specific
- Example: "Actor takes four steps to window, pauses, pulls curtain in final second"
- Each shot needs ONE camera move + ONE subject action
- Shorter clips (4-5s) follow instructions more reliably

## Dialogue Formatting
- Place dialogue in dedicated block BELOW prose description
- Keep lines concise and natural
- Timing: 4s clip = 1-2 exchanges, 8s clip = more dialogue
- Label speakers consistently

## Audio Cues
- For silent shots: add one small ambient sound ("distant traffic hiss")
- Describe diegetic sound precisely: "faint rail screech, train brakes hiss, muffled announcement (-20 LUFS)"
- Native audio generation - be explicit about what you want to hear
- Specify audio levels in LUFS when needed

## Clip Length
- 4-5 second clips follow instructions better
- Composite multiple short clips in editing vs single long clip
- Better to stitch 2x 4s clips than generate 1x 8s clip

## Iterative Refinement
- Use remix for controlled tweaks: "same shot, switch to 85 mm"
- Pin working versions and adjust ONE element at a time
- "same lighting, new palette: teal, sand, rust"
"""


# Camera movement vocabulary
CAMERA_MOVEMENTS = [
    "static locked-off shot",
    "slow dolly in",
    "slow dolly out",
    "crane up",
    "crane down",
    "slow pan left",
    "slow pan right",
    "handheld ENG camera",
    "gimbal-stabilized tracking",
    "slow tilt up",
    "slow tilt down",
    "orbit around subject",
]

# Lighting setups
LIGHTING_SETUPS = [
    "soft window light, natural fill",
    "three-point lighting: key from camera right, soft fill left, rim back",
    "single source dramatic side light",
    "overhead soft light, minimal shadows",
    "golden hour backlight with lens flare",
    "cool moonlight through window, warm practical lamp",
    "high-key bright even lighting",
    "low-key dramatic shadows",
    "ring light close-up (beauty/vlog style)",
]

# Lens/cinematography styles
CINEMATOGRAPHY_STYLES = [
    "iPhone selfie, slightly wide angle",
    "50mm standard lens, natural perspective",
    "85mm portrait lens, shallow DOF",
    "35mm documentary style",
    "anamorphic 2.0x lens, horizontal flares",
    "fisheye distortion for energy",
    "macro close-up, extreme shallow focus",
    "vintage film emulation (Kodak Vision3 500T)",
]

# Color palettes
COLOR_PALETTES = {
    "warm_natural": ["warm beige", "soft cream", "golden honey", "terracotta", "sage green"],
    "cool_modern": ["steel blue", "soft gray", "white", "mint green", "charcoal"],
    "vibrant_energy": ["coral pink", "bright yellow", "teal", "orange", "purple"],
    "earthy_organic": ["forest green", "warm brown", "rust orange", "stone gray", "ivory"],
}


def get_camera_movement(energy_level: int) -> str:
    """Select camera movement based on energy level."""
    if energy_level <= 3:
        return "static locked-off shot"
    elif energy_level <= 6:
        return "slow dolly in"
    else:
        return "handheld ENG camera"


def get_lighting_setup(setting: str) -> str:
    """Select lighting based on setting."""
    lighting_map = {
        "home_kitchen": "soft window light with warm practical lamp fill",
        "home_office": "overhead soft light from ceiling fixture, computer screen glow",
        "outdoor": "natural golden hour backlight, soft environmental fill",
        "living_room": "warm lamp key light, cool window fill",
        "gym": "overhead fluorescent, hard directional shadows",
        "car": "dashboard glow, windshield ambient light",
    }
    return lighting_map.get(setting, "natural soft lighting, even fill")


def get_cinematography_style(camera_style: str) -> str:
    """Map camera style to cinematography terminology."""
    style_map = {
        "handheld_selfie": "iPhone selfie, 26mm equivalent, slight wide angle distortion",
        "tripod": "50mm standard lens locked-off, natural perspective",
        "handheld_shaky": "handheld ENG camera, natural shake and movement",
    }
    return style_map.get(camera_style, "handheld smartphone, natural perspective")


def format_dialogue_block(script: str, speaker: str = "Creator") -> str:
    """Format dialogue according to Sora guidelines."""
    return f"""
DIALOGUE:
{speaker}: "{script}"
"""


def get_audio_cues(setting: str, audio: bool) -> str:
    """Generate audio cues for the scene."""
    if not audio:
        # Silent clips should have one small ambient sound
        ambient_map = {
            "home_kitchen": "faint dishwasher hum, subtle cabinet close",
            "home_office": "distant traffic hiss, soft keyboard click",
            "outdoor": "gentle wind rustle, distant bird chirp",
            "living_room": "soft fabric rustle, ambient room tone",
            "gym": "distant weight clank, air conditioning hum",
            "car": "engine idle, road noise",
        }
        return f"Audio: {ambient_map.get(setting, 'subtle room tone, minimal ambient')}"
    else:
        # Audio clips have dialogue + ambient
        ambient_map = {
            "home_kitchen": "soft kitchen ambiance, faint appliance hum (-25 LUFS)",
            "home_office": "quiet room tone, distant traffic (-28 LUFS)",
            "outdoor": "natural outdoor ambiance, wind and birds (-22 LUFS)",
            "living_room": "soft room tone, subtle furnishing sounds (-26 LUFS)",
            "gym": "ambient gym sounds, distant music (-24 LUFS)",
            "car": "engine rumble, road noise, muffled exterior (-23 LUFS)",
        }
        return f"Audio: Clear natural speech with {ambient_map.get(setting, 'minimal background ambiance (-26 LUFS)')}"

# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This is a TikTok UGC video generation engine that creates videos from creative specs using AI models. It generates dual video types (50% silent Kling videos, 50% audio Sora videos) with a human approval gate before expensive video generation.

**Single API Provider:** All models (Nano Banana Pro, Gemini Flash 3.0, Kling 2.6, Sora 2 Pro) are accessed through Kie AI.

**Pipeline Flow:**
```
Creative Spec → Image Generation → Script Generation → [Approval Gate] → Video Generation
```

## Common Commands

### Setup
```bash
# Create virtual environment and install dependencies
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your API keys
```

### Generate Videos
```bash
# Basic generation
python main.py generate --product "Vitamin D3 Gummies" --category "health_supplement"

# Force audio video (Sora 2, $1.20)
python main.py generate --product "Yoga Mat" --category "fitness" --force-audio

# Force silent video (Kling, $0.79)
python main.py generate --product "Coffee Maker" --category "kitchen" --force-silent

# Skip video generation (test image/script only)
python main.py generate --product "Test Product" --category "test" --skip-video

# Force specific angle/persona
python main.py generate --product "Product" --category "test" --angle "objection_handling_comment" --persona "fit_mom_enthusiast"
```

### List Available Options
```bash
python main.py list angles
python main.py list personas
```

## Architecture

### Core Modules

**generation_engine/creative_spec.py**
- Defines the "DNA" of a video (angle, persona, audio flag, accent)
- Hardcoded templates for MVP: 7 angles, 5 personas
- `CreativeSpec`, `Persona`, `Product` data classes
- Random selection logic with 50/50 audio/silent split

**generation_engine/image_gen.py**
- Generates first frame (720x1280, 9:16 ratio)
- Kie AI Nano Banana Pro ($0.05)
- Incorporates Sora 2 cinematography guidelines for consistent prompting

**generation_engine/script_gen.py**
- Generates 12-second scripts for audio videos
- Kie AI Gemini Flash 3.0 ($0.00015)
- Structured: Hook (0-2s) → Message (3-7s) → CTA (8-12s)

**generation_engine/video_gen.py**
- Silent videos: Kie AI Kling 2.6 ($0.79)
- Audio videos: Kie AI Sora 2 Pro ($1.20)
- Implements official Sora 2 prompting guidelines

**generation_engine/approval_gate.py**
- CLI-based human review before video generation
- Actions: Approve, Reject, Regenerate Image, Regenerate Script, Quit
- Prevents wasting money on bad specs

**generation_engine/sora_guidelines.py**
- Official OpenAI Sora 2 prompting best practices
- Camera movement, lighting, cinematography terminology
- Dialogue formatting, audio cues, color palettes
- Helper functions for generating Sora-compliant prompts

**generation_engine/config.py**
- API key (Kie AI only), endpoint, directory structure
- Cost constants, video settings (12s, 720x1280)
- Kie AI base URL

**main.py**
- Orchestrates the full pipeline
- Handles CLI arguments and command routing
- Saves metadata JSON for each generation

### Key Design Patterns

**Single API Provider:**
- All models accessed through Kie AI API
- Nano Banana Pro (images), Gemini Flash 3.0 (scripts), Kling 2.6 (silent), Sora 2 Pro (audio)
- No fallback providers - simplified architecture

**Sora 2 Prompting Integration:**
- All video/image prompts use official Sora 2 guidelines
- Structured prompts: Camera/Framing → Lighting → Subject/Action → Style → Audio
- Dialogue in dedicated blocks below prose description
- Granular action beats (e.g., "Actor takes four steps at 2-second mark, pauses, then turns to camera")
- Specified color palettes (3-5 anchor colors) and LUFS levels for audio

**Data Flow:**
1. `CreativeSpec` generated with angle/persona/audio/accent
2. First frame image generated using spec → saved to `output/frames/`
3. Script generated (if audio) using spec → plain text
4. Human approval gate reviews image + script + spec
5. Video generated using first frame + script (if audio) → saved to `output/videos/`
6. Metadata JSON saved to `output/metadata/` with full spec, costs, approval status

### Output Structure
```
output/
├── frames/          # First frame images (720x1280 PNG)
├── videos/          # Generated videos (MP4, 12 seconds)
└── metadata/        # Generation metadata JSON
```

## API Provider Strategy

**Kie AI** is the single provider for all AI models:
- Nano Banana Pro (images): $0.05
- Gemini Flash 3.0 (scripts): $0.00015
- Kling 2.6 (silent video): $0.79
- Sora 2 Pro (audio video): $1.20

**Single API Key:** Only `KIE_AI_API_KEY` is required. No fallback providers.

## Hardcoded Templates (MVP)

### Angles (7 options)
- `objection_handling_comment` - Responding to skeptical comment
- `personal_experience_transformation` - Before/after story
- `personal_experience_discovery` - Discovery moment
- `product_demo_before_after` - Visual transformation
- `product_demo_howto` - Tutorial/how-to
- `social_proof_everyone` - Leveraging popularity
- `authority_secret` - Expert knowledge reveal

### Personas (5 archetypes)
- `fit_mom_enthusiast` - Relatable wellness mom (25-34F, energy 8)
- `young_professional_skeptic` - Initially skeptical convert (25-34M, energy 5)
- `wellness_enthusiast` - High-energy influencer type (18-24F, energy 9)
- `practical_dad` - No-nonsense practical guy (35-44M, energy 6)
- `health_conscious_professional` - Professional woman (35-44F, energy 7)

### Accents (for audio videos)
- general_american, southern_american, california, new_york
- british_rp, australian

## Cost Tracking

Average per video: **$0.99-$1.04**
- Image: $0.05 (Nano Banana Pro)
- Script: $0.00015 (Gemini 2.5 Flash)
- Video: $0.79 (Kling) or $1.20 (Sora)

Always update `COSTS` dict in `config.py` when API pricing changes.

## Important Constraints

**Video Specs:**
- Duration: Exactly 12 seconds
- Resolution: 720x1280 (9:16 aspect ratio)
- Format: MP4 (H.264 + AAC)
- FPS: 30

**Sora 2 Prompting Rules:**
- Keep action beats granular and specific
- One camera move + one subject action per shot
- Dialogue in dedicated block BELOW prose description
- Specify color palettes (3-5 anchor colors)
- Include audio cues with LUFS levels for ambient sound
- Use professional cinematography terminology

**Approval Gate:**
- Always review before video generation (saves money)
- Regenerations allowed up to 3 times
- Track all approval decisions in metadata

## Testing

When testing new features:
1. Use `--skip-video` flag to test image/script generation only (cheaper)
2. Start with `--force-silent` (Kling is cheaper than Sora)
3. Use `--angle` and `--persona` flags to test specific combinations
4. Check `output/metadata/` for generation logs and costs

## Future Integration Points

This is a sub-module of a larger Control Plane system. Future phases will add:
- Database storage (creative_spec, post_instance tables)
- TikTok posting automation
- Kalodata measurement integration
- Learning loop (promote/kill logic based on performance)

When adding features, maintain compatibility with the existing pipeline flow and metadata structure.

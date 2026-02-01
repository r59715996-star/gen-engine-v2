# Generation Engine

Video content generation pipeline for TikTok UGC videos with Sora 2 guidelines integration.

## Overview

This is a sub-module of the Control Plane that generates UGC-style videos from structured creative specs.

**Pipeline:**
```
Creative Spec → Image Generation → Script Generation → [Approval Gate] → Video Generation
```

**Key Features:**
- Dual video types: Silent (Kling 2.6, $0.79) and Audio (Sora 2 Pro, $1.20)
- **Official Sora 2 prompting guidelines** integrated for optimal video quality
- **Single API provider:** Kie AI (Nano Banana Pro, Gemini Flash 3.0, Kling 2.6, Sora 2 Pro)
- Human approval gate before expensive video generation
- Hardcoded angle/persona templates for MVP
- CLI-based review interface

## Setup

1. Clone the repo and install dependencies:
```bash
cd ~/gen-engine
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and add your API key:
```bash
cp .env.example .env
# Edit .env with your Kie AI API key
```

3. Required API key:
- `KIE_AI_API_KEY` - All-in-one provider for:
  - Nano Banana Pro (image generation)
  - Gemini Flash 3.0 (script generation)
  - Kling 2.6 (silent videos)
  - Sora 2 Pro (audio videos)

## Usage

### Generate a video
```bash
python main.py generate --product "Vitamin D3 Gummies" --category "health_supplement"
```

### Force audio/silent mode
```bash
# Force audio video (Sora 2, $1.20)
python main.py generate --product "Yoga Mat" --category "fitness" --force-audio

# Force silent video (Kling, $0.79)
python main.py generate --product "Coffee Maker" --category "kitchen" --force-silent
```

### Skip video generation (test image/script only)
```bash
python main.py generate --product "Test Product" --category "test" --skip-video
```

### List available options
```bash
python main.py list angles
python main.py list personas
```

## File Structure

```
gen-engine/
├── generation_engine/
│   ├── __init__.py
│   ├── config.py           # API key, settings, Kie AI endpoint
│   ├── creative_spec.py    # Spec generation (angles, personas)
│   ├── sora_guidelines.py  # Official Sora 2 prompting best practices
│   ├── image_gen.py        # Kie AI Nano Banana Pro integration
│   ├── script_gen.py       # Kie AI Gemini Flash 3.0 integration
│   ├── video_gen.py        # Kie AI Kling 2.6 & Sora 2 Pro integration
│   └── approval_gate.py    # CLI review interface
├── main.py                 # Orchestrator
├── requirements.txt
├── .env.example
├── README.md
├── DESIGN.md
└── output/                 # Generated files
    ├── frames/             # First frame images
    ├── videos/             # Generated videos
    └── metadata/           # Generation metadata
```

## Approval Gate

Before generating the expensive video ($0.79-$1.20), you'll review:
- Creative spec (angle, persona, audio flag)
- First frame image (opens in default viewer)
- Script (if audio video)
- Cost estimate

Options:
- `[a]` Approve - Generate video
- `[r]` Reject - Skip this spec
- `[i]` Regenerate Image - Try new first frame
- `[s]` Regenerate Script - Try new script
- `[q]` Quit - Exit session

## Cost Breakdown (Kie AI All-in-One)

| Component | Model | Cost |
|-----------|-------|------|
| Image | Nano Banana Pro | $0.05 |
| Script | Gemini Flash 3.0 | $0.00015 |
| Video - Silent | Kling 2.6 | $0.79 |
| Video - Audio | Sora 2 Pro | $1.20 |
| **Average per video** | | **$0.99** |

All models accessed through single Kie AI API.

## Sora 2 Prompting Guidelines Integration

This system incorporates **official OpenAI Sora 2 prompting best practices** for maximum video quality:

**Cinematography Guidelines:**
- Precise camera & framing terminology (wide establishing shot, eye level)
- Specific lighting with color temperature (soft window light, warm lamp fill)
- Professional terminology (anamorphic lens, shallow DOF, 180° shutter)
- Granular action beats (actor takes four steps, pauses, pulls curtain)

**Dialogue & Audio:**
- Dialogue in dedicated blocks below prose description
- Natural speech patterns with specific accent control
- Audio cues with LUFS levels (-20 to -28 LUFS for ambient)
- Native audio generation synced with visuals

**Color & Style:**
- 3-5 anchor colors for consistency
- Color palettes matched to persona energy levels
- iPhone capture aesthetic with natural imperfections

**Sources:**
- [Sora 2 Prompting Guide (OpenAI Cookbook)](https://cookbook.openai.com/examples/sora/sora2_prompting_guide)
- [WaveSpeedAI: Sora 2 Tips 2026](https://wavespeed.ai/blog/posts/sora-2-prompting-tips-better-videos-2026/)
- [Atlabs: Best Practices 2026](https://www.atlabs.ai/blog/sora-2-prompt-guide)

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
- `fit_mom_enthusiast` - Relatable wellness mom
- `young_professional_skeptic` - Initially skeptical convert
- `wellness_enthusiast` - High-energy influencer type
- `practical_dad` - No-nonsense practical guy
- `health_conscious_professional` - Professional who prioritizes health

## Next Steps

1. Test end-to-end with 1 product
2. Validate API integrations
3. Generate 10 test videos (5 silent, 5 audio)
4. Refine prompts based on output quality
5. Integrate with Control Plane posting/measurement

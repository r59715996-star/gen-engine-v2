# Gen Engine V2

AI video generation pipeline for TikTok UGC content. Takes a product name and generates a complete short-form video — first frame, script, and final video — through a provider-agnostic abstraction layer with human approval gates before expensive generation steps.

**Why V2:** V1 was config-file driven (pass a JSON, get a video). V2 adds creative intelligence — it generates the creative spec itself (angle, persona, accent, audio strategy) from hardcoded marketing templates, then routes through Sora 2 prompting guidelines for cinema-quality output.

## Pipeline

```
Product + Category
    |
[1. Creative Spec] ── select angle (7 options) + persona (5 archetypes) + audio flag (50/50)
    |
[2. Image Gen] ───── Nano Banana Pro → 720x1280 first frame ($0.05)
    |
[3. Script Gen] ──── Gemini Flash 3.0 → 12s dialogue: hook → message → CTA ($0.00015)
    |
[4. Approval Gate] ─ CLI review: approve / reject / regenerate image / regenerate script
    |
[5. Video Gen] ───── Kling 2.6 or Sora 2 Pro → 720x1280 MP4, 12 seconds ($0.79-$1.20)
    |
Output: MP4 + metadata JSON with full spec, costs, approval status
```

### Creative spec generation

Each video gets a randomly selected "DNA":

**Angles** (what story to tell):
- `objection_handling_comment` — responding to a skeptical TikTok comment
- `personal_experience_transformation` — before/after story
- `product_demo_before_after` — visual transformation demo
- `authority_secret` — expert knowledge reveal
- + 3 more

**Personas** (who's telling it):
- `fit_mom_enthusiast` (25-34F, energy 8)
- `young_professional_skeptic` (25-34M, energy 5)
- `wellness_enthusiast` (18-24F, energy 9)
- + 2 more

**Dual video types:** 50% silent (visual storytelling, Kling 2.6) / 50% audio (synced speech, Sora 2 Pro)

### Sora 2 prompting integration

All video prompts follow official OpenAI Sora 2 guidelines:
- Professional cinematography terminology (camera movement, lighting, depth of field)
- Granular action beats with specific timing
- Dialogue in dedicated blocks below visual description
- 3-5 anchor colors for consistency
- Audio cues with LUFS level specifications

## Provider abstraction

```
[Provider Interface]
    |
    ├── Kie AI (default) ── Nano Banana Pro, Gemini Flash 3.0, Kling 2.6, Sora 2 Pro
    ├── Replicate ───────── Veo 3.1, Nano Banana Pro (via Replicate API)
    └── (extensible) ────── implement GenerationProvider interface
```

Switch providers with one env var change — no code modifications needed.

### Cost per video

| Component | Model | Cost |
|-----------|-------|------|
| Image | Nano Banana Pro | $0.05 |
| Script | Gemini Flash 3.0 | $0.00015 |
| Video (silent) | Kling 2.6 | $0.79 |
| Video (audio) | Sora 2 Pro | $1.20 |
| **Average** | | **~$0.99** |

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add your API keys to .env
```

Required:
```bash
KIE_AI_API_KEY=...              # default provider
# OR
GENERATION_PROVIDER=replicate
REPLICATE_API_TOKEN=...         # alternative provider
```

## Usage

```bash
# Generate a video (random angle/persona)
python main.py generate --product "Vitamin D3 Gummies" --category "health_supplement"

# Force audio video (Sora 2 Pro, $1.20)
python main.py generate --product "Yoga Mat" --category "fitness" --force-audio

# Force silent video (Kling 2.6, $0.79)
python main.py generate --product "Coffee Maker" --category "kitchen" --force-silent

# Test image + script only (skip expensive video gen)
python main.py generate --product "Test" --category "test" --skip-video

# Force specific creative spec
python main.py generate --product "Product" --category "test" \
  --angle objection_handling_comment --persona fit_mom_enthusiast

# List available angles/personas
python main.py list angles
python main.py list personas
```

## Adding a new provider

```python
# generation_engine/providers/my_provider.py
class MyProvider(GenerationProvider):
    def generate_image(self, prompt, aspect_ratio, resolution) -> tuple[str, float]: ...
    def generate_script(self, prompt, temperature) -> tuple[str, float]: ...
    def generate_video(self, prompt, image_path, audio, duration) -> tuple[str, float]: ...
    def download_result(self, url, save_path) -> Path: ...
```

Register in `providers/__init__.py`, set `GENERATION_PROVIDER=my_provider` in `.env`.

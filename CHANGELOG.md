# Changelog

## v3.0 - Simplified Single Provider Architecture

### Major Changes

#### Removed All Fallback Providers
- **Single API:** Only Kie AI API key required
- **Removed dependencies:** `openai`, `google-generativeai`, `replicate`
- **Simplified codebase:** No fallback logic, cleaner architecture
- **All models via Kie AI:**
  - Nano Banana Pro (images)
  - Gemini Flash 3.0 (scripts)
  - Kling 2.6 (silent videos)
  - Sora 2 Pro (audio videos)

#### Code Changes

**Removed functions:**
- `generate_first_frame_dalle()` - DALL-E 3 fallback removed
- `generate_kling_video_replicate()` - Replicate fallback removed
- `generate_sora_video_openai()` - OpenAI Sora fallback removed
- `poll_sora_status_openai()` - OpenAI polling removed

**Simplified functions:**
- `generate_first_frame()` - Now only uses Kie AI
- `generate_video()` - Removed fallback logic
- `generate_script()` - Now uses Kie AI Gemini Flash 3.0 instead of Google direct

**Configuration:**
- Removed `OPENAI_API_KEY`, `GOOGLE_API_KEY`, `REPLICATE_API_TOKEN`
- Only `KIE_AI_API_KEY` required
- Updated `.env.example` to single key

#### Benefits

1. **Simpler Setup**: One API key instead of four
2. **Cleaner Code**: Removed ~300 lines of fallback logic
3. **Easier Maintenance**: Single provider integration
4. **Consistent Costs**: All models from one provider
5. **Reduced Dependencies**: 3 fewer Python packages

### Breaking Changes

**Required Migration:**
- Remove old API keys from `.env` (optional but clean)
- Only `KIE_AI_API_KEY` is now required
- Old deployments with fallback providers will need updating

### Migration Guide

1. Update `.env`:
   ```bash
   # Remove these (no longer used):
   # OPENAI_API_KEY=...
   # GOOGLE_API_KEY=...
   # REPLICATE_API_TOKEN=...

   # Keep only:
   KIE_AI_API_KEY=your_kie_ai_key_here
   ```

2. Update dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run as normal - everything works the same, just simpler

---

## v2.0 - Sora Guidelines + Kie AI Integration

### Major Changes

#### 1. Official Sora 2 Prompting Guidelines Integration
- **New file**: `sora_guidelines.py` with official OpenAI best practices
- **Enhanced prompts** for both image and video generation
- **Cinematography terminology**: Precise camera movements, lighting setups, lens descriptions
- **Structured dialogue blocks**: Separate from visual description per Sora guidelines
- **Granular action beats**: Specific timing and motion descriptions
- **Color palette consistency**: 3-5 anchor colors per video
- **Audio cues with LUFS levels**: Professional audio specifications

**Sources:**
- [OpenAI Sora 2 Cookbook](https://cookbook.openai.com/examples/sora/sora2_prompting_guide)
- [WaveSpeedAI Guide 2026](https://wavespeed.ai/blog/posts/sora-2-prompting-tips-better-videos-2026/)
- [Atlabs Best Practices](https://www.atlabs.ai/blog/sora-2-prompt-guide)

#### 2. Kie AI as Primary Provider
- **Image Generation**: Nano Banana Pro ($0.05) via Kie AI
- **Silent Videos**: Kling 2.6 ($0.79) via Kie AI
- **Audio Videos**: Sora 2 Pro ($1.20) via Kie AI
- **Automatic fallbacks**: DALL-E 3, OpenAI Sora, Replicate Kling if Kie AI unavailable

#### 3. Enhanced Prompt Engineering

**Image Generation (`image_gen.py`):**
- Sora-style structured prompts with sections:
  - Camera & Framing
  - Lighting (with color temperature)
  - Subject details
  - Background (with bokeh specifications)
  - Style guidelines
- Color palette selection based on persona energy
- Cinematography style mapping
- Professional terminology

**Silent Videos (`video_gen.py`):**
- Granular action beats with specific timing
- Camera movement selection based on energy level
- Lighting setup per setting
- Anchor colors for consistency
- Audio cues for silent clips (ambient sounds)

**Audio Videos (`video_gen.py`):**
- Dialogue in dedicated block below prose
- Facial expression progression mapped to angles
- Speaking style and gesture descriptions
- Accent and delivery specifications
- Audio cues with LUFS levels
- Emotional arc throughout clip

### New Functions

**`sora_guidelines.py`:**
- `get_camera_movement(energy_level)` - Select camera movement based on energy
- `get_lighting_setup(setting)` - Setting-specific lighting
- `get_cinematography_style(camera_style)` - Professional terminology
- `format_dialogue_block(script)` - Sora-compliant dialogue formatting
- `get_audio_cues(setting, audio)` - Scene-appropriate audio specifications
- Color palette dictionaries (warm_natural, cool_modern, vibrant_energy, earthy_organic)

**`image_gen.py`:**
- `generate_first_frame_kie_ai()` - Kie AI (Nano Banana Pro) integration
- `generate_first_frame_dalle()` - Fallback to DALL-E 3
- `poll_kie_ai_job()` - Job status polling for Kie AI
- Enhanced `build_image_prompt()` with Sora guidelines

**`video_gen.py`:**
- `generate_kling_video_kie_ai()` - Kie AI Kling 2.6 integration
- `generate_sora_video_kie_ai()` - Kie AI Sora 2 Pro integration
- `generate_kling_video_replicate()` - Fallback to Replicate
- `generate_sora_video_openai()` - Fallback to OpenAI
- `poll_kie_ai_video_job()` - Video job polling
- `get_expression_progression()` - Map angles to emotional arcs
- Enhanced prompts with Sora guidelines

### Configuration Changes

**`config.py`:**
- Added `KIE_AI_API_KEY`
- Added `KIE_AI_BASE_URL`
- Updated `COSTS` dictionary:
  - `nano_banana_image`: $0.05
  - `kling_video`: $0.79 (Kling 2.6)
  - `sora_video`: $1.20 (Sora 2 Pro)

**`.env.example`:**
- `KIE_AI_API_KEY` as primary provider
- OpenAI, Replicate marked as fallbacks

### Improvements

1. **Better Video Quality**: Sora guidelines ensure optimal prompt structure
2. **Cost Consistency**: Same costs, better provider reliability
3. **Professional Terminology**: Cinematography language for better results
4. **Granular Control**: Specific action beats, lighting, camera movements
5. **Automatic Fallbacks**: Graceful degradation if Kie AI unavailable
6. **Color Consistency**: Palette selection matched to persona
7. **Audio Specifications**: LUFS levels, accent control, ambient sounds

### Breaking Changes

**None** - All changes are backwards compatible. Existing creative specs work as before.

### Migration Guide

**For new users:**
1. Get `KIE_AI_API_KEY` from Kie AI
2. Add to `.env` file
3. Run as normal - Kie AI will be used by default

**For existing users:**
1. If you have `KIE_AI_API_KEY`: Add to `.env`, system will use Kie AI
2. If you don't: System falls back to OpenAI/Replicate automatically
3. No code changes needed

### Testing

Test the enhanced system:
```bash
# Test with Kie AI (if key available)
python main.py generate --product "Test Product" --category "test" --skip-video

# Force DALL-E fallback (for comparison)
# (Temporarily remove KIE_AI_API_KEY from .env)
```

### Performance

- **Kling 2.6**: Improved motion consistency vs 2.5
- **Sora 2 Pro**: Better audio sync, more natural delivery
- **Nano Banana Pro**: Similar quality to DALL-E 3 at comparable cost

### Documentation

- Updated README with Sora guidelines section
- Added sources and references
- Updated file structure diagram
- Updated cost breakdown table

# Video Generation Engine Design (V2 Stack)

## Overview

This is a pure design document for the generation engine sub-module. We're using the V2 Stack approach: dual video types (50% silent Kling videos, 50% audio Sora videos).

**Goal**: Design a Python module that takes a creative spec as input and outputs a ready-to-post TikTok video.

---

## Pipeline Flow

```
Creative Spec Generation
    ↓
Image Generation (first frame)
    ↓
Script Generation (if audio=True)
    ↓
[APPROVAL GATE] ← Human reviews: image, script, creative spec
    ↓
    Approved? → Video Generation (Kling or Sora)
    Rejected? → Regenerate or discard
    ↓
Output: MP4 + metadata
```

**Key Design Decision**: Human approval BEFORE video generation to avoid wasting $0.79-$1.20 on obviously bad videos.

---

## 1. Creative Spec Generation

### Purpose
Define the "DNA" of a video before generating it. This is what the Control Plane will use to track, learn, and iterate.

### Input Factors

#### **1.1 Angle** (Video Type/Format)
The strategic approach or hook type for the video.

**Options**:
- **Objection Handling** - Addressing common concerns/doubts
  - Variant: TikTok comment reply (responding to real or fictitious comment)
  - Variant: FAQ style ("People always ask me...")

- **Personal Experience** - First-person testimonial/story
  - Variant: Transformation story ("I used to struggle with X")
  - Variant: Discovery moment ("I found this and it changed everything")

- **Product Demonstration** - Showing product in use
  - Variant: Before/after
  - Variant: How-to/tutorial

- **Social Proof** - Leveraging others' experiences
  - Variant: "Everyone's talking about this"
  - Variant: "My friend told me about X"

- **Authority/Expertise** - Educational or expert positioning
  - Variant: "Here's what most people don't know"
  - Variant: Professional recommendation

**Design Question**: Should we constrain to 5-7 core angles, or allow taxonomy to expand dynamically based on Kalodata analysis?

---

#### **1.2 Persona** (Who is speaking)
The character/avatar delivering the message.

**Persona Dimensions**:

**Demographics**:
- Age band: 18-24, 25-34, 35-44, 45+
- Gender: Male, Female, Non-binary
- Ethnicity/appearance: (for avatar generation consistency)

**Psychographics**:
- Energy level: Low (calm, measured) → High (excited, enthusiastic)
- Credibility type:
  - Peer (relatable, "just like you")
  - Expert (professional, authoritative)
  - Aspirational (successful, inspiring)

**Visual Style**:
- Setting: Home office, kitchen, gym, outdoor, car, etc.
- Lighting: Natural, ring light, dim/moody
- Camera: Selfie-style, tripod, handheld shaky

**Design Question**: How do we represent persona as structured data? JSON schema?

```json
{
  "persona_id": "fit_mom_enthusiast_001",
  "age_band": "25-34",
  "gender": "female",
  "energy_level": 8,
  "credibility_type": "peer",
  "setting": "home_kitchen",
  "lighting": "natural",
  "camera_style": "handheld_selfie"
}
```

---

#### **1.3 Audio** (Yes/No)
Binary flag determining video type and cost.

- **audio=False** → Silent video (Kling 2.5 Pro, $0.79)
  - Visual storytelling only
  - TikTok will add music/sound later
  - Best for: Product demos, aesthetic shots, before/after

- **audio=True** → Audio video (Sora 2, $1.20)
  - Synchronized speech/narration
  - Native audio from Sora
  - Best for: Testimonials, explanations, storytelling

**Decision Logic** (from Control Plane):
- 50/50 split by default
- Can shift based on performance (if audio videos outperform, increase ratio)

---

#### **1.4 Accent** (What are people hearing)
For audio=True videos only.

**Accent Options**:
- **US Regional**:
  - General American (neutral)
  - Southern
  - New York/Northeast
  - California/West Coast

- **UK Regional**:
  - Received Pronunciation (BBC English)
  - London
  - Scottish
  - Irish

- **Other English**:
  - Australian
  - Canadian
  - Indian
  - South African

**Design Consideration**:
- Does Sora 2 support accent specification in prompts?
- If not, we may need TTS (text-to-speech) pre-generation + lip-sync (adds cost)
- V1 Stack already has TTS + Sync Labs pathway ($0.33 additional)

**Fallback Strategy**:
- If Sora doesn't support accent natively, use:
  - ElevenLabs TTS ($0.20/1K chars) with accent voice selection
  - Sync Labs for lip-sync ($0.12/video)
  - Total cost: ~$1.12 for audio video (vs $1.20 Sora native)

---

### Creative Spec Data Structure

```json
{
  "creative_spec_id": "uuid-here",
  "angle": "objection_handling_comment_reply",
  "persona": {
    "persona_id": "fit_mom_enthusiast_001",
    "age_band": "25-34",
    "gender": "female",
    "energy_level": 8,
    "credibility_type": "peer",
    "setting": "home_kitchen",
    "lighting": "natural",
    "camera_style": "handheld_selfie"
  },
  "audio": true,
  "accent": "general_american",
  "product": {
    "product_id": "prod_123",
    "name": "Vitamin D3 Gummies",
    "category": "health_supplement",
    "image_url": "https://..."
  },
  "generated_at": "2026-02-01T12:00:00Z",
  "taxonomy_version": "v1.2"
}
```

---

## 2. Image Generation (First Frame)

### Purpose
Generate the opening frame that sets the visual tone and will be used as a reference for video generation.

### Inputs
- Creative spec (persona, angle, setting)
- Product reference image (optional)
- Style constraints (UGC aesthetic, 9:16 ratio)

---

### 2.1 Decomposing TikTok Video Elements

To maximize control, we need to break down what makes a "realistic TikTok first frame":

#### **Visual Elements**:

1. **Subject** (The person/avatar)
   - Facial expression matching angle (excited, concerned, confident)
   - Eye contact (looking at camera vs away)
   - Body position (centered, off-center, close-up vs medium shot)
   - Hand gestures (pointing, holding product, open palm)

2. **Product Placement** (If visible in frame)
   - Position: Held in hand, on counter, in frame corner
   - Focus: Sharp (in focus) vs soft (background blur)
   - Size: Dominant vs subtle

3. **Background/Setting**
   - Environment: Kitchen, office, gym, outdoor
   - Depth: Bokeh effect (blurred background) vs sharp
   - Props: Minimal vs contextual (coffee mug, laptop, plants)

4. **Lighting**
   - Type: Natural window light, ring light, overhead
   - Direction: Front-lit, side-lit, backlit
   - Quality: Soft vs harsh shadows

5. **Framing**
   - Aspect ratio: 9:16 (TikTok vertical)
   - Composition: Rule of thirds, centered, headroom
   - Crop: Tight headshot, medium (chest up), wide (waist up)

6. **Camera Quality**
   - Resolution: Crisp (iPhone 15 Pro) vs slightly grainy (older phone)
   - Focus: Perfect vs slight blur (authentic UGC feel)
   - Stabilization: Stable tripod vs handheld shake

---

### 2.2 Prompt Engineering Strategy

**Base Prompt Template**:
```
A {age_band} {gender} with {energy_level} energy in a {setting},
shot with {camera_style} on an iPhone in {lighting} lighting.
{facial_expression}, {body_position}.
{product_placement if applicable}.
Background: {background_description}.
9:16 vertical aspect ratio, UGC aesthetic, authentic feel,
{quality_descriptor}.
```

**Example Populated Prompt**:
```
A 25-34 year old woman with high energy in a bright home kitchen,
shot with handheld selfie style on an iPhone in natural window lighting.
Excited facial expression, looking directly at camera, holding a
bottle of Vitamin D3 gummies in her right hand at chest level.
Background: Blurred kitchen counter with coffee mug and plants.
9:16 vertical aspect ratio, UGC aesthetic, authentic feel,
slightly grainy to look real, not professional.
```

---

### 2.3 Reference Images

To improve consistency and control, we need multiple reference inputs:

#### **Reference Image Types**:

1. **Product Image** (Required)
   - High-res product photo
   - Used to ensure product looks accurate
   - Fed as reference to image gen API

2. **Persona Avatar** (Optional, for consistency across videos)
   - If we want same "person" across multiple videos
   - Generate once, reuse as reference
   - Tools: Midjourney character reference, Stable Diffusion LoRA

3. **Setting/Background Template** (Optional)
   - Pre-generated background scenes (kitchen, gym, etc.)
   - Ensures visual consistency
   - Can be composited in post

**Design Decision**:
- **Option A (Flexible)**: Generate fresh image each time, no references
  - Pros: Maximum variety
  - Cons: Inconsistent persona, harder to build "character"

- **Option B (Consistent)**: Create persona library, reuse avatars
  - Pros: Character consistency, brand recognition
  - Cons: More upfront work, less variety

**Recommendation**: Start with Option A (flexible), transition to Option B once winning personas are identified.

---

### 2.4 Image Gen API Choice

**Options**:
1. **DALL-E 3** (OpenAI)
   - Cost: $0.040 per image (1024x1024 standard)
   - Quality: High, photorealistic
   - Control: Good prompt following

2. **Nano Banana Pro** (via API)
   - Cost: $0.05 per image
   - Quality: High
   - Control: Good for portraits

3. **Flux Pro** (Replicate)
   - Cost: ~$0.055 per image
   - Quality: Excellent photorealism
   - Control: Best for UGC-style images

**Recommendation**: Start with DALL-E 3 (familiar, reliable), test Flux Pro for quality comparison.

---

### 2.5 Post-Processing (Optional)

After initial image generation, optional enhancements:

- **Resize to exact 720x1280** (9:16, TikTok standard)
- **Add subtle grain/noise** for authentic UGC look
- **Adjust exposure/contrast** to match phone camera aesthetic
- **Face detection + centering** to ensure subject is framed properly

**Tool**: Pillow (Python Imaging Library) or OpenCV

---

## 3. Script Generation (Audio Videos Only)

### Purpose
Generate natural-sounding, conversion-optimized dialogue for the avatar to speak.

### Inputs
- Creative spec (angle, persona, product)
- Hook templates (from Kalodata taxonomy)
- Product benefits/features
- Target video duration (12 seconds)

---

### 3.1 Script Structure for 12-Second Videos

**Timing Breakdown**:
- **0-2 seconds**: Hook (grab attention, stop scroll)
- **3-7 seconds**: Core message (benefit, story, objection handling)
- **8-12 seconds**: Call-to-action or payoff (link in bio, social proof)

**Example Scripts by Angle**:

#### Objection Handling (Comment Reply)
```
[0-2s] "Wait, you think Vitamin D doesn't work?"
[3-7s] "I thought the same until I tried these gummies. My energy levels changed in two weeks."
[8-12s] "Not sponsored, just sharing what worked for me. Link in bio."
```

#### Personal Experience
```
[0-2s] "I used to be exhausted every afternoon."
[3-7s] "My doctor said low Vitamin D. These gummies changed everything."
[8-12s] "Three months in, I feel like a different person."
```

#### Product Demo
```
[0-2s] "These taste better than candy."
[3-7s] "Two gummies a day, no pills to swallow. My kids actually remind me to take them."
[8-12s] "Best $20 I've spent on my health."
```

---

### 3.2 Script Generation Strategy

**LLM Prompt Template**:
```
You are writing a 12-second UGC TikTok script for {product_name}.

PERSONA: {persona_description}
ANGLE: {angle_type}
HOOK TEMPLATE: {hook_from_taxonomy}
PRODUCT BENEFITS: {product_benefits}

CONSTRAINTS:
- Exactly 12 seconds when spoken naturally (~30-40 words)
- Conversational, authentic language (no marketing speak)
- Hook in first 2 seconds (must stop scroll)
- One clear benefit or story point
- Natural speech patterns (contractions, pauses, "um", "like")
- End with soft CTA or social proof

OUTPUT: Plain text script, no formatting.
```

**LLM Choice**:
- **Gemini 2.5 Flash**: $0.00015 per script (~300 tokens)
- **GPT-4o-mini**: $0.00025 per script
- **Claude Haiku**: $0.00025 per script

**Recommendation**: Gemini 2.5 Flash (cheapest, good quality for scripts)

---

### 3.3 Script Variants (Mutations)

For the learning loop, generate multiple script variants from same spec:

**Variant Dimensions**:
1. **Hook variation**: Different opening lines
2. **Tone variation**: Enthusiastic vs calm vs skeptical
3. **Detail level**: Technical vs emotional vs story-based
4. **CTA variation**: Link in bio vs DM me vs "Let me know if you try it"

**Example Variants for Same Spec**:
- Variant A: "Wait, you're still taking pills?"
- Variant B: "I used to hate taking vitamins."
- Variant C: "My doctor recommended these and I'm obsessed."

---

## 4. Video Generation

### Purpose
Convert the first frame + script into a realistic, high-converting TikTok video.

### 4.1 Video Type Decision Logic

**Input**: `creative_spec.audio` (boolean)

```python
if creative_spec.audio == False:
    # Silent video path
    video = generate_kling_video(first_frame, visual_prompt)
    cost = 0.79
else:
    # Audio video path
    video = generate_sora_video(first_frame, script, accent)
    cost = 1.20
```

---

### 4.2 Silent Video Generation (Kling 2.5 Pro)

**API**: Kling 2.5 Pro via Replicate or direct API

**Inputs**:
- First frame (720x1280 image)
- Visual prompt (no dialogue, focus on motion/actions)

**Visual Prompt Template**:
```
A {persona_description} in a {setting}, shot with {camera_style}.
{action_description}.
Camera movement: {camera_movement}.
Duration: 12 seconds.
Smooth motion, natural body language, authentic UGC feel.
```

**Example Visual Prompt**:
```
A 25-34 year old woman in a bright kitchen, shot with handheld selfie camera.
She picks up a bottle of gummies from the counter, examines it with a smile,
then looks at the camera with enthusiasm.
Camera movement: Slight handheld shake, zoom in slightly.
Duration: 12 seconds.
Smooth motion, natural body language, authentic UGC feel.
```

**Kling-Specific Settings**:
- Duration: 12 seconds
- Resolution: 1080p (will resize to 720x1280)
- FPS: 30-48
- Motion strength: Medium (not too static, not too fast)
- Elements feature: Character consistency ON

**Cost**: $0.79 per 12-second video

---

### 4.3 Audio Video Generation (Sora 2)

**API**: OpenAI Sora 2

**Inputs**:
- First frame (720x1280 image)
- Script (dialogue text)
- Persona accent (if supported)

**Prompt Template**:
```
A {persona_description} speaking directly to camera in a {setting}.
Shot with {camera_style}.
DIALOGUE: "{script_text}"
The person speaks naturally with {accent} accent, with appropriate facial expressions
and body language matching the tone of the script.
Camera: {camera_movement}.
Duration: 12 seconds.
Audio: Natural speech, clear voice, slight background ambiance.
```

**Example Sora Prompt**:
```
A 25-34 year old woman speaking directly to camera in a bright home kitchen.
Shot with handheld selfie style.
DIALOGUE: "Wait, you think Vitamin D doesn't work? I thought the same until
I tried these gummies. My energy levels changed in two weeks. Not sponsored,
just sharing what worked for me."
The person speaks naturally with general American accent, with appropriate
facial expressions (skeptical → confident → enthusiastic) and natural hand
gestures.
Camera: Slight handheld movement, zoom in slightly during key points.
Duration: 12 seconds.
Audio: Natural speech, clear voice, slight kitchen background ambiance.
```

**Sora-Specific Settings**:
- Model: `sora-2`
- Duration: 12 seconds
- Resolution: 720x1280 (9:16)
- Reference frame: First frame (from image gen)
- Audio: Native synchronized audio

**Cost**: $1.20 per 12-second video

---

### 4.4 Fallback: TTS + Lip-Sync (If Sora Doesn't Support Accent Control)

If Sora doesn't allow accent specification or quality is inconsistent:

**Alternative Pipeline**:
1. **Generate Silent Video** (Kling or Sora without audio): $0.79
2. **Generate Voice** (ElevenLabs TTS with accent selection): ~$0.20
3. **Sync Lips** (Sync Labs): $0.12
4. **Composite** (FFmpeg): $0.00

**Total Cost**: ~$1.11 (comparable to Sora native)

**Pros**:
- More accent control (ElevenLabs has 100+ voices)
- Better voice quality customization
- Can reuse voices for consistency

**Cons**:
- Extra processing steps
- Potential lip-sync quality issues
- Longer generation time

**Recommendation**: Test Sora 2 native audio first. If quality/control is insufficient, fall back to TTS + Sync Labs.

---

### 4.5 Post-Processing & Quality Control

After video generation, apply:

1. **Resize/Crop** to exact 720x1280 if needed
2. **Trim** to exactly 12 seconds (some APIs overshoot)
3. **Audio Normalization** (if audio=True): -14 LUFS (TikTok standard)
4. **Add Subtle Compression** for authentic phone video look
5. **Metadata Injection**: Embed creative_spec_id, persona, angle in video metadata

**Tool**: FFmpeg

---

## 5. Approval Gate (Human-in-the-Loop)

### Purpose
Review generated assets BEFORE expensive video generation to avoid wasting money on poor-quality specs.

### What Gets Reviewed
1. **Creative Spec** - The video concept (angle, persona, audio flag, accent)
2. **First Frame Image** - The opening shot (does it look good? On-brand? Realistic?)
3. **Script** (if audio=True) - The dialogue (does it flow? Sound natural? Hit the hook?)

### Review Interface Options

**Option A: CLI Review (Simplest for MVP)**
```bash
$ python generation_engine.py generate --product prod_123

[1/3] Generating creative spec...
✓ Spec generated: objection_handling_comment_reply
  - Persona: fit_mom_enthusiast (25-34, female, high energy)
  - Audio: True
  - Accent: general_american

[2/3] Generating first frame...
✓ First frame saved: ./output/frames/uuid.png
  Preview: file://./output/frames/uuid.png

[3/3] Generating script...
✓ Script:
  "Wait, you think Vitamin D doesn't work? I thought the same until
   I tried these gummies. My energy levels changed in two weeks.
   Not sponsored, just sharing what worked for me."

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
REVIEW REQUIRED
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Image: ./output/frames/uuid.png
Script: [shown above]
Estimated video cost: $1.24

Approve and generate video? (y/n/r to regenerate): _
```

**Option B: Web Dashboard (For scaling later)**
- Gallery view of generated frames
- Script displayed alongside image
- Approve/Reject/Regenerate buttons
- Batch approval for multiple specs

**Recommendation**: Start with Option A (CLI), transition to Option B when generating >20 videos/day.

---

### Approval Actions

**Approve** → Proceed to video generation
- Cost: $0.79 (Kling) or $1.20 (Sora)
- Save video to output folder
- Update metadata with approval timestamp

**Reject** → Discard spec, no video generated
- Log rejection reason (optional)
- Move to next spec
- Sunk cost: ~$0.04 (image gen only)

**Regenerate** → Keep spec, regenerate image or script
- Regenerate image: Try different prompt variation
- Regenerate script: Try different hook/tone
- Regenerate both: Start over with same spec
- Cost: Additional $0.04 per regeneration

---

### Approval Metadata

Track approval decisions for learning:

```json
{
  "approval": {
    "status": "approved",
    "reviewed_by": "human",
    "reviewed_at": "2026-02-01T12:35:00Z",
    "rejection_reason": null,
    "regeneration_count": 0
  }
}
```

This data helps identify:
- Which spec types get rejected often (angle/persona issues)
- Which image gen prompts produce bad frames
- Which script styles don't sound natural

---

## 6. Output Format & Metadata

### Video File
- **Format**: MP4 (H.264 video, AAC audio)
- **Resolution**: 720x1280 (9:16)
- **Duration**: 12 seconds
- **FPS**: 30
- **Bitrate**: ~2 Mbps (target ~3 MB file size)

### Metadata JSON
```json
{
  "video_id": "uuid-here",
  "creative_spec_id": "uuid-from-spec",
  "generated_at": "2026-02-01T12:30:00Z",
  "cost": {
    "image_gen": 0.04,
    "script_gen": 0.00015,
    "video_gen": 1.20,
    "total": 1.24015
  },
  "components": {
    "first_frame_url": "s3://bucket/frames/uuid.png",
    "script": "Wait, you think Vitamin D doesn't work?...",
    "video_url": "s3://bucket/videos/uuid.mp4"
  },
  "creative_spec": { /* full spec object */ },
  "api_versions": {
    "image_gen": "dall-e-3",
    "script_gen": "gemini-2.5-flash",
    "video_gen": "sora-2"
  }
}
```

---

## 7. Design Decisions (User Confirmed)

### ✅ Confirmed Decisions:

1. **Persona Strategy**: Fresh generation each time (MVP)
   - Generate new persona/avatar for every video
   - Maximum variety, tests more combinations
   - Easier to start (no upfront persona library work)

2. **Accent Approach**: Test Sora native first
   - Use Sora 2's native accent control via prompting
   - If quality/control insufficient, fall back to TTS + Lip-sync later
   - Start simple, add complexity only if needed

3. **Taxonomy Source**: Hardcoded templates for MVP
   - Start with 5-7 angle templates (objection handling, personal experience, demo, etc.)
   - 3-5 persona archetypes (fit mom, young professional, skeptic, enthusiast, etc.)
   - Don't wait for Phase 0 Kalodata tagging to complete
   - Add Kalodata integration in Phase 2

4. **Quality Control**: Human approval gate before video generation
   - Review image, script, and creative spec before generating video
   - CLI-based approval for MVP (approve/reject/regenerate)
   - Prevents wasting $1+ on obviously bad videos
   - Allows iteration on cheaper components (image/script)

---

### 🤔 Open Questions (Still Need Answers):

1. **Caching Strategy**:
   - Cache first frames for reuse across variants?
   - Cache scripts for similar products?
   - **Recommendation**: No caching in MVP, add later if needed

2. **Error Handling**:
   - If Sora/Kling API fails, retry with same prompt or different prompt?
   - Or fall back to slideshow (FFmpeg) immediately?
   - **Recommendation**: Retry once with same prompt, then manual intervention

3. **Batch Generation**:
   - Generate 1 video at a time (sequential approval)?
   - Or generate 10 specs → review batch → approve/reject → generate videos?
   - **Recommendation**: Start sequential (1 at a time), batch later for efficiency

---

## 8. Implementation Plan (Next Steps)

### Phase 1: Core Module Structure (MVP)

**Goal**: Build working Python module with approval gate

**Components to Build**:

1. **`creative_spec.py`** - Creative spec generation
   - Hardcoded angle templates (5-7 options)
   - Hardcoded persona archetypes (3-5 options)
   - Random selection logic (50/50 audio split)
   - JSON schema definition

2. **`image_gen.py`** - First frame generation
   - DALL-E 3 integration
   - Prompt template system
   - 9:16 aspect ratio enforcement
   - Output: 720x1280 PNG

3. **`script_gen.py`** - Script generation (audio videos only)
   - Gemini 2.5 Flash integration
   - 12-second script templates
   - Hook + message + CTA structure
   - Output: Plain text script

4. **`approval_gate.py`** - Human review interface
   - CLI-based review (display image, script, spec)
   - Approve/Reject/Regenerate actions
   - Metadata logging (approval decisions)

5. **`video_gen.py`** - Video generation (post-approval)
   - Kling 2.5 Pro integration (silent videos)
   - Sora 2 integration (audio videos)
   - Polling/status checking
   - Output: 720x1280 MP4

6. **`main.py`** - Orchestrator
   - Pipeline workflow (spec → image → script → approval → video)
   - Error handling and retries
   - Cost tracking
   - Metadata aggregation

---

### Phase 2: Testing & Validation

1. **Test with 1 product** (end-to-end)
   - Generate 2 specs (1 silent, 1 audio)
   - Review approval gate UX
   - Validate API integrations
   - Check output quality

2. **Generate 10 videos** (5 silent, 5 audio)
   - Test variety across angles/personas
   - Validate cost estimates
   - Identify failure modes

3. **Iterate on prompts**
   - Refine image gen prompts for better UGC aesthetic
   - Adjust script templates for natural flow
   - Tune video gen prompts for realism

---

### Phase 3: Integration with Control Plane

1. Add database storage (creative_spec, post_instance tables)
2. Connect to posting automation (TikTok API)
3. Link to measurement pipeline (Kalodata)
4. Build learning loop (promote/kill logic)

---

### File Structure

```
control_plane/
├── generation_engine/
│   ├── __init__.py
│   ├── creative_spec.py      # Spec generation
│   ├── image_gen.py           # DALL-E integration
│   ├── script_gen.py          # Gemini integration
│   ├── video_gen.py           # Kling/Sora integration
│   ├── approval_gate.py       # CLI review interface
│   └── config.py              # API keys, settings
├── main.py                    # Orchestrator
├── requirements.txt           # Dependencies
└── .env.example               # API key template
```

---

### Dependencies

```txt
# requirements.txt
openai>=1.0.0           # DALL-E 3, Sora 2
google-generativeai     # Gemini 2.5 Flash
requests                # HTTP client
pillow                  # Image processing
python-dotenv           # Environment variables
replicate               # Kling API (if using Replicate)
```

---

### API Keys Required

```bash
# .env
OPENAI_API_KEY=sk-...
GOOGLE_API_KEY=...
REPLICATE_API_TOKEN=...  # If using Kling via Replicate
```

---

## Estimated Costs (V2 Stack)

**Per Video Average**:
- Image gen: $0.04
- Script gen: $0.00015 (if audio=True, else $0)
- Video gen (50% Kling): $0.79
- Video gen (50% Sora): $1.20
- **Average**: ($0.79 + $1.20) / 2 + $0.04 = **$0.99 - $1.04 per video**

**For 100 Videos**:
- 50 silent videos: $41.50
- 50 audio videos: $62.00
- **Total**: ~$103.50

**For 1,000 Videos**:
- **Total**: ~$1,035

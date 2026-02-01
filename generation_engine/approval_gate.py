"""
Approval Gate - Human-in-the-Loop Review Interface

Allows human review of generated assets BEFORE expensive video generation.
Reviews: creative spec, first frame image, script (if audio).
"""

import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import Optional

from .config import METADATA_DIR, COSTS
from .creative_spec import CreativeSpec


@dataclass
class ApprovalDecision:
    """Record of a human approval decision."""
    spec_id: str
    status: str  # "approved", "rejected", "regenerate_image", "regenerate_script"
    reviewed_at: str
    rejection_reason: Optional[str] = None
    regeneration_count: int = 0
    notes: Optional[str] = None


def display_spec_summary(spec: CreativeSpec) -> None:
    """Display creative spec summary in terminal."""

    print("\n" + "=" * 60)
    print("CREATIVE SPEC")
    print("=" * 60)
    print(f"  Spec ID:     {spec.spec_id[:8]}...")
    print(f"  Angle:       {spec.angle_name}")
    print(f"  Audio:       {'Yes' if spec.audio else 'No (silent video)'}")
    if spec.audio:
        print(f"  Accent:      {spec.accent}")
    print()
    print("  PERSONA:")
    print(f"    Type:      {spec.persona.persona_id}")
    print(f"    Age:       {spec.persona.age_band}")
    print(f"    Gender:    {spec.persona.gender}")
    print(f"    Energy:    {spec.persona.energy_level}/10")
    print(f"    Setting:   {spec.persona.setting}")
    print()
    print("  PRODUCT:")
    print(f"    Name:      {spec.product.name}")
    print(f"    Category:  {spec.product.category}")


def display_image_preview(image_path: Path) -> None:
    """Display image path and attempt to open in default viewer."""

    print("\n" + "=" * 60)
    print("FIRST FRAME IMAGE")
    print("=" * 60)
    print(f"  Path: {image_path}")
    print()

    # Try to open image in default viewer (macOS)
    if sys.platform == "darwin":
        try:
            subprocess.run(["open", str(image_path)], check=True)
            print("  [Image opened in Preview]")
        except subprocess.CalledProcessError:
            print("  [Could not open image automatically]")
    elif sys.platform == "linux":
        try:
            subprocess.run(["xdg-open", str(image_path)], check=True)
            print("  [Image opened in default viewer]")
        except subprocess.CalledProcessError:
            print("  [Could not open image automatically]")
    else:
        print("  [Open the image manually to review]")


def display_script(script: str) -> None:
    """Display generated script in terminal."""

    print("\n" + "=" * 60)
    print("SCRIPT")
    print("=" * 60)
    print()
    print(f'  "{script}"')
    print()
    word_count = len(script.split())
    print(f"  Word count: {word_count} (~{word_count * 0.35:.1f} seconds)")


def display_cost_estimate(spec: CreativeSpec) -> None:
    """Display estimated cost for video generation."""

    print("\n" + "=" * 60)
    print("COST ESTIMATE")
    print("=" * 60)

    image_cost = COSTS["nano_banana_image"]
    script_cost = COSTS["gemini_flash_script"] if spec.audio else 0
    video_cost = COSTS["sora_video"] if spec.audio else COSTS["kling_video"]

    print(f"  Image generation:  ${image_cost:.4f} (already spent)")
    if spec.audio:
        print(f"  Script generation: ${script_cost:.5f} (already spent)")
    print(f"  Video generation:  ${video_cost:.2f} (if approved)")
    print()
    print(f"  TOTAL if approved: ${image_cost + script_cost + video_cost:.2f}")
    print(f"  Sunk cost if rejected: ${image_cost + script_cost:.4f}")


def get_user_decision() -> tuple[str, Optional[str]]:
    """
    Prompt user for approval decision.

    Returns:
        Tuple of (decision, notes/reason)
    """

    print("\n" + "=" * 60)
    print("REVIEW DECISION")
    print("=" * 60)
    print()
    print("  [a] Approve - Generate video")
    print("  [r] Reject - Skip this spec")
    print("  [i] Regenerate Image - Try new first frame")
    print("  [s] Regenerate Script - Try new script (audio only)")
    print("  [q] Quit - Exit review session")
    print()

    while True:
        choice = input("  Your choice: ").strip().lower()

        if choice == "a":
            return "approved", None

        elif choice == "r":
            reason = input("  Rejection reason (optional): ").strip()
            return "rejected", reason if reason else None

        elif choice == "i":
            return "regenerate_image", None

        elif choice == "s":
            return "regenerate_script", None

        elif choice == "q":
            return "quit", None

        else:
            print("  Invalid choice. Enter a, r, i, s, or q.")


def save_approval_decision(decision: ApprovalDecision) -> Path:
    """Save approval decision to metadata file."""

    path = METADATA_DIR / f"{decision.spec_id}_approval.json"
    with open(path, "w") as f:
        json.dump(asdict(decision), f, indent=2)
    return path


def review_and_approve(
    spec: CreativeSpec,
    image_path: Path,
    script: Optional[str] = None,
    regeneration_count: int = 0,
) -> ApprovalDecision:
    """
    Present generated assets for human review.

    Displays:
    - Creative spec summary
    - First frame image (opens in viewer)
    - Script (if audio video)
    - Cost estimate

    Returns:
        ApprovalDecision with user's choice
    """

    # Display all components
    display_spec_summary(spec)
    display_image_preview(image_path)

    if spec.audio and script:
        display_script(script)

    display_cost_estimate(spec)

    # Get user decision
    status, notes = get_user_decision()

    # Handle quit
    if status == "quit":
        print("\n  Exiting review session.")
        raise KeyboardInterrupt("User quit review session")

    # Create decision record
    decision = ApprovalDecision(
        spec_id=spec.spec_id,
        status=status,
        reviewed_at=datetime.utcnow().isoformat() + "Z",
        rejection_reason=notes if status == "rejected" else None,
        regeneration_count=regeneration_count,
        notes=notes,
    )

    # Save decision
    save_approval_decision(decision)

    # Print confirmation
    print()
    if status == "approved":
        print("  ✓ APPROVED - Proceeding to video generation...")
    elif status == "rejected":
        print(f"  ✗ REJECTED - Skipping this spec. Reason: {notes or 'None provided'}")
    elif status == "regenerate_image":
        print("  ↻ REGENERATE IMAGE - Will generate new first frame...")
    elif status == "regenerate_script":
        print("  ↻ REGENERATE SCRIPT - Will generate new script...")

    return decision


def batch_review_summary(decisions: list[ApprovalDecision]) -> None:
    """Print summary of batch review session."""

    print("\n" + "=" * 60)
    print("BATCH REVIEW SUMMARY")
    print("=" * 60)

    approved = sum(1 for d in decisions if d.status == "approved")
    rejected = sum(1 for d in decisions if d.status == "rejected")
    regen_image = sum(1 for d in decisions if d.status == "regenerate_image")
    regen_script = sum(1 for d in decisions if d.status == "regenerate_script")

    print(f"  Approved:           {approved}")
    print(f"  Rejected:           {rejected}")
    print(f"  Regenerate Image:   {regen_image}")
    print(f"  Regenerate Script:  {regen_script}")
    print(f"  Total reviewed:     {len(decisions)}")

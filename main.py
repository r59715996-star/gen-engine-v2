#!/usr/bin/env python3
"""
Generation Engine - Main Orchestrator

Pipeline: Creative Spec → Image → Script → [Approval Gate] → Video

Usage:
    python main.py generate --product "Vitamin D3 Gummies" --category "health_supplement"
    python main.py generate --product "Yoga Mat" --category "fitness" --force-audio
    python main.py generate --product "Coffee Maker" --category "kitchen" --force-silent
"""

import argparse
import json
import sys
from pathlib import Path
from datetime import datetime

from generation_engine.creative_spec import (
    CreativeSpec,
    Product,
    generate_creative_spec,
    list_angles,
    list_personas,
)
from generation_engine.image_gen import generate_first_frame, get_prompt_preview
from generation_engine.script_gen import generate_script, get_script_prompt_preview
from generation_engine.video_gen import generate_video, get_video_prompt_preview
from generation_engine.approval_gate import review_and_approve, ApprovalDecision
from generation_engine.config import METADATA_DIR, OUTPUT_DIR


def save_generation_metadata(
    spec: CreativeSpec,
    image_path: Path,
    script: str = None,
    video_path: Path = None,
    costs: dict = None,
    approval: ApprovalDecision = None,
) -> Path:
    """Save complete generation metadata to JSON file."""

    metadata = {
        "spec": spec.to_dict(),
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "outputs": {
            "first_frame": str(image_path) if image_path else None,
            "script": script,
            "video": str(video_path) if video_path else None,
        },
        "costs": costs or {},
        "approval": {
            "status": approval.status if approval else None,
            "reviewed_at": approval.reviewed_at if approval else None,
            "rejection_reason": approval.rejection_reason if approval else None,
        },
    }

    path = METADATA_DIR / f"{spec.spec_id}_metadata.json"
    with open(path, "w") as f:
        json.dump(metadata, f, indent=2)

    return path


def run_generation_pipeline(
    product_name: str,
    product_category: str,
    product_benefits: list = None,
    force_audio: bool = None,
    force_angle: str = None,
    force_persona: str = None,
    skip_video: bool = False,
) -> dict:
    """
    Run the complete generation pipeline for a single video.

    Pipeline:
    1. Generate creative spec
    2. Generate first frame image
    3. Generate script (if audio)
    4. [Approval Gate] - Human review
    5. Generate video (if approved)

    Args:
        product_name: Name of the product
        product_category: Product category
        product_benefits: List of product benefits (optional)
        force_audio: Force audio/silent mode (None = random 50/50)
        force_angle: Force specific angle (None = random)
        force_persona: Force specific persona (None = random)
        skip_video: If True, stop after approval (for testing)

    Returns:
        Dict with generation results and metadata
    """

    costs = {
        "image_gen": 0,
        "script_gen": 0,
        "video_gen": 0,
        "total": 0,
    }

    # Create product object
    product = Product(
        product_id=f"prod_{product_name.lower().replace(' ', '_')}",
        name=product_name,
        category=product_category,
        benefits=product_benefits or [],
    )

    print("\n" + "=" * 60)
    print("GENERATION ENGINE")
    print("=" * 60)
    print(f"  Product: {product_name}")
    print(f"  Category: {product_category}")

    # Step 1: Generate creative spec
    print("\n[1/4] Generating creative spec...")
    spec = generate_creative_spec(
        product=product,
        force_audio=force_audio,
        force_angle=force_angle,
        force_persona=force_persona,
    )
    print(f"  ✓ Spec ID: {spec.spec_id[:8]}...")
    print(f"  ✓ Angle: {spec.angle_name}")
    print(f"  ✓ Persona: {spec.persona.persona_id}")
    print(f"  ✓ Audio: {'Yes' if spec.audio else 'No'}")

    # Step 2: Generate first frame
    print("\n[2/4] Generating first frame image...")
    image_path, image_cost = generate_first_frame(spec)
    costs["image_gen"] = image_cost
    print(f"  ✓ Image saved: {image_path}")
    print(f"  ✓ Cost: ${image_cost:.4f}")

    # Step 3: Generate script (if audio)
    script = None
    if spec.audio:
        print("\n[3/4] Generating script...")
        script, script_cost = generate_script(spec)
        costs["script_gen"] = script_cost
        print(f"  ✓ Script generated ({len(script.split())} words)")
        print(f"  ✓ Cost: ${script_cost:.5f}")
    else:
        print("\n[3/4] Skipping script (silent video)")

    # Step 4: Approval gate
    print("\n[4/4] Entering approval gate...")

    regeneration_count = 0
    max_regenerations = 3

    while regeneration_count < max_regenerations:
        approval = review_and_approve(
            spec=spec,
            image_path=image_path,
            script=script,
            regeneration_count=regeneration_count,
        )

        if approval.status == "approved":
            break

        elif approval.status == "rejected":
            # Save metadata and return early
            costs["total"] = sum(costs.values())
            metadata_path = save_generation_metadata(
                spec=spec,
                image_path=image_path,
                script=script,
                video_path=None,
                costs=costs,
                approval=approval,
            )
            return {
                "status": "rejected",
                "spec": spec,
                "image_path": image_path,
                "script": script,
                "video_path": None,
                "costs": costs,
                "metadata_path": metadata_path,
            }

        elif approval.status == "regenerate_image":
            print("\n  Regenerating image...")
            image_path, image_cost = generate_first_frame(spec)
            costs["image_gen"] += image_cost
            regeneration_count += 1
            print(f"  ✓ New image saved: {image_path}")

        elif approval.status == "regenerate_script":
            if spec.audio:
                print("\n  Regenerating script...")
                script, script_cost = generate_script(spec)
                costs["script_gen"] += script_cost
                regeneration_count += 1
                print(f"  ✓ New script generated")
            else:
                print("\n  Cannot regenerate script for silent video")

    # Step 5: Generate video (if approved and not skipped)
    video_path = None
    if approval.status == "approved" and not skip_video:
        print("\n[5/5] Generating video...")
        video_path, video_cost = generate_video(
            spec=spec,
            first_frame_path=image_path,
            script=script,
        )
        costs["video_gen"] = video_cost
        print(f"  ✓ Video saved: {video_path}")
        print(f"  ✓ Cost: ${video_cost:.2f}")
    elif skip_video:
        print("\n[5/5] Skipping video generation (--skip-video flag)")

    # Calculate total cost
    costs["total"] = sum(v for k, v in costs.items() if k != "total")

    # Save metadata
    metadata_path = save_generation_metadata(
        spec=spec,
        image_path=image_path,
        script=script,
        video_path=video_path,
        costs=costs,
        approval=approval,
    )

    print("\n" + "=" * 60)
    print("GENERATION COMPLETE")
    print("=" * 60)
    print(f"  Spec ID:    {spec.spec_id}")
    print(f"  Image:      {image_path}")
    if script:
        print(f"  Script:     {len(script.split())} words")
    if video_path:
        print(f"  Video:      {video_path}")
    print(f"  Total cost: ${costs['total']:.2f}")
    print(f"  Metadata:   {metadata_path}")

    return {
        "status": "completed" if video_path else "approved_no_video",
        "spec": spec,
        "image_path": image_path,
        "script": script,
        "video_path": video_path,
        "costs": costs,
        "metadata_path": metadata_path,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Generation Engine - Create TikTok UGC videos"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Generate command
    gen_parser = subparsers.add_parser("generate", help="Generate a video")
    gen_parser.add_argument("--product", required=True, help="Product name")
    gen_parser.add_argument("--category", required=True, help="Product category")
    gen_parser.add_argument("--benefits", nargs="+", help="Product benefits")
    gen_parser.add_argument("--force-audio", action="store_true", help="Force audio video")
    gen_parser.add_argument("--force-silent", action="store_true", help="Force silent video")
    gen_parser.add_argument("--angle", help="Force specific angle")
    gen_parser.add_argument("--persona", help="Force specific persona")
    gen_parser.add_argument("--skip-video", action="store_true", help="Stop after approval (no video gen)")

    # List command
    list_parser = subparsers.add_parser("list", help="List available options")
    list_parser.add_argument("type", choices=["angles", "personas"], help="What to list")

    args = parser.parse_args()

    if args.command == "generate":
        # Determine audio mode
        force_audio = None
        if args.force_audio:
            force_audio = True
        elif args.force_silent:
            force_audio = False

        try:
            result = run_generation_pipeline(
                product_name=args.product,
                product_category=args.category,
                product_benefits=args.benefits,
                force_audio=force_audio,
                force_angle=args.angle,
                force_persona=args.persona,
                skip_video=args.skip_video,
            )
            sys.exit(0 if result["status"] in ["completed", "approved_no_video"] else 1)

        except KeyboardInterrupt:
            print("\n\nGeneration cancelled by user.")
            sys.exit(1)

    elif args.command == "list":
        if args.type == "angles":
            print("\nAvailable angles:")
            for angle in list_angles():
                print(f"  - {angle}")
        elif args.type == "personas":
            print("\nAvailable personas:")
            for persona in list_personas():
                print(f"  - {persona}")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()

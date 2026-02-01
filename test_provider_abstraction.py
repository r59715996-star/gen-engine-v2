#!/usr/bin/env python
"""
Integration test for provider abstraction layer.
Tests that the provider factory and configuration work correctly.
"""

import os
import sys


def test_provider_factory():
    """Test that provider factory loads correctly with defaults."""
    from generation_engine.providers import get_provider

    provider = get_provider()
    assert provider is not None, "Provider should not be None"
    assert type(provider).__name__ == "KieAIProvider", f"Expected KieAIProvider, got {type(provider).__name__}"

    # Check default models
    assert provider.image_model == "nano-banana-pro", f"Expected nano-banana-pro, got {provider.image_model}"
    assert provider.script_model == "gemini-3-flash", f"Expected gemini-3-flash, got {provider.script_model}"
    assert provider.video_silent_model == "kling-2.6/image-to-video"
    assert provider.video_audio_model == "kling-2.6/image-to-video"

    print("✓ Provider factory test passed")


def test_custom_models():
    """Test that custom model configuration works."""
    # Set custom models
    os.environ["IMAGE_MODEL"] = "custom-image-model"
    os.environ["SCRIPT_MODEL"] = "custom-script-model"
    os.environ["VIDEO_SILENT_MODEL"] = "custom-silent-model"
    os.environ["VIDEO_AUDIO_MODEL"] = "custom-audio-model"

    # Need to reimport to pick up new env vars
    import importlib
    import generation_engine.providers
    importlib.reload(generation_engine.providers)

    from generation_engine.providers import get_provider
    provider = get_provider()

    assert provider.image_model == "custom-image-model"
    assert provider.script_model == "custom-script-model"
    assert provider.video_silent_model == "custom-silent-model"
    assert provider.video_audio_model == "custom-audio-model"

    # Clean up
    del os.environ["IMAGE_MODEL"]
    del os.environ["SCRIPT_MODEL"]
    del os.environ["VIDEO_SILENT_MODEL"]
    del os.environ["VIDEO_AUDIO_MODEL"]

    print("✓ Custom model configuration test passed")


def test_cost_configuration():
    """Test that cost configuration works."""
    from generation_engine.config import get_cost

    # Test default costs
    image_cost = get_cost("image")
    assert image_cost == 0.05, f"Expected 0.05, got {image_cost}"

    script_cost = get_cost("script")
    assert script_cost == 0.00015, f"Expected 0.00015, got {script_cost}"

    # Test custom costs
    os.environ["IMAGE_COST"] = "0.10"
    os.environ["SCRIPT_COST"] = "0.001"

    # Reimport to pick up new env vars
    import importlib
    import generation_engine.config
    importlib.reload(generation_engine.config)

    from generation_engine.config import get_cost as get_cost_new
    image_cost = get_cost_new("image")
    assert image_cost == 0.10, f"Expected 0.10, got {image_cost}"

    script_cost = get_cost_new("script")
    assert script_cost == 0.001, f"Expected 0.001, got {script_cost}"

    # Clean up
    del os.environ["IMAGE_COST"]
    del os.environ["SCRIPT_COST"]

    print("✓ Cost configuration test passed")


def test_module_imports():
    """Test that all generation modules import correctly."""
    try:
        from generation_engine import image_gen, script_gen, video_gen
        from generation_engine.providers import get_provider

        # Verify key functions exist
        assert hasattr(image_gen, "generate_first_frame")
        assert hasattr(script_gen, "generate_script")
        assert hasattr(video_gen, "generate_video")

        print("✓ Module imports test passed")
    except ImportError as e:
        print(f"✗ Module import failed: {e}")
        sys.exit(1)


def test_provider_interface():
    """Test that provider implements required interface methods."""
    from generation_engine.providers import get_provider

    provider = get_provider()

    # Check that all required methods exist
    assert hasattr(provider, "generate_image"), "Provider missing generate_image method"
    assert hasattr(provider, "generate_script"), "Provider missing generate_script method"
    assert hasattr(provider, "generate_video"), "Provider missing generate_video method"
    assert hasattr(provider, "download_result"), "Provider missing download_result method"

    print("✓ Provider interface test passed")


if __name__ == "__main__":
    print("Running provider abstraction tests...\n")

    try:
        test_module_imports()
        test_provider_factory()
        test_custom_models()
        test_cost_configuration()
        test_provider_interface()

        print("\n✅ All tests passed!")
        sys.exit(0)
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

"""Video generation processor. Processes markdown input files against a single video profile."""

from pathlib import Path
from typing import Dict, Any, Optional, Tuple, List
from loguru import logger
from alive_progress import alive_bar

from ..api.client import ReplicateClient
from .input_discovery import discover_and_parse_markdown_inputs
from .profile_loader import load_active_profiles
from ..models.processing import ProcessingContext
from ..models.processing_config import ProcessingConfig
from ..utils.timestamp_handler import create_run_directory_name
from .video_processor import VideoProcessor


def _create_run_directory(output_dir: Path) -> Path:
    """
    Create flat timestamped output directory for this run.

    Format: YYMMDD_HHMMSS_IMG-TO-VIDEO-PAIRS
    """
    dir_name = create_run_directory_name()
    run_dir = output_dir / dir_name
    run_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"Output directory: {run_dir}")
    return run_dir


def _process_all_videos(
    config: ProcessingConfig,
) -> Tuple[int, float, List[Dict[str, Any]]]:
    """Process all video generations for markdown inputs."""
    total = len(config.markdown_inputs)
    success_count = 0
    total_cost = 0.0
    all_adjustments = []

    # Create video processor
    processor = VideoProcessor(config.client, config.profile, config.run_dir)

    # Create alive-progress bar
    with alive_bar(total, title="Generating videos") as bar:
        for md_input in config.markdown_inputs:
            # Process single video
            video_cost, adjustment_info = processor.process(md_input)

            # Track adjustment if any
            if adjustment_info and adjustment_info.get("reason"):
                adjustment_record = {
                    "input_file": md_input.md_filename,
                    "profile": config.profile["name"],
                    **adjustment_info,
                }
                all_adjustments.append(adjustment_record)

            success_count += 1
            total_cost += video_cost

            # Advance progress bar
            bar()

    return success_count, total_cost, all_adjustments


def process_videos(
    context: ProcessingContext, profile: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Process markdown input files with one video profile.

    Args:
        context: ProcessingContext with all required paths and client
        profile: Optional pre-loaded profile dict. If None, loads from profiles_dir.

    Returns:
        Dictionary with processing results

    Raises:
        Exception: On any processing failure (fail-fast)
    """
    # 1. Discover and parse markdown inputs
    markdown_inputs = discover_and_parse_markdown_inputs(context.input_dir)
    logger.info(f"Found {len(markdown_inputs)} markdown input(s)")

    # 2. Load video profile (single profile expected) - skip if already loaded
    if profile is None:
        active_profiles = load_active_profiles(context.profiles_dir)
        if len(active_profiles) != 1:
            raise Exception(
                f"Expected exactly 1 active profile, found {len(active_profiles)}. "
                f"Please ensure only one .yaml file exists in {context.profiles_dir}"
            )
        profile = active_profiles[0]
    logger.info(f"Loaded video profile: {profile['name']}")

    # 3. Create flat timestamped output directory
    run_dir = _create_run_directory(context.output_dir)

    # 4. Process all markdown inputs with profile
    total = len(markdown_inputs)
    processing_config = ProcessingConfig(
        client=context.client,
        markdown_inputs=markdown_inputs,
        profile=profile,
        run_dir=run_dir,
    )
    success_count, total_cost, all_adjustments = _process_all_videos(processing_config)

    return {
        "total": total,
        "success": success_count,
        "failed": total - success_count,
        "cost": total_cost,
        "output_dir": run_dir,
        "adjustments": all_adjustments,
    }

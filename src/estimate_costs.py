#!/usr/bin/env python
"""Standalone cost estimation script - calculates costs without generating videos."""
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Tuple

from src.processing.input_discovery import discover_and_parse_markdown_inputs
from src.processing.profile_loader import load_active_profiles
from src.processing.cost_calculator import calculate_video_cost
from src.processing.duration_handler import process_duration, convert_to_seconds
from src.config.settings import INPUT_DIR, PROFILES_DIR, OUTPUT_DIR
from src.config.profile_constants import ProfileKeys
from src.models.markdown_input import InputMarkdown
from src.models.cost_report_data import CostReportData
from src.output.cost_report_formatter import CostReportFormatter
from loguru import logger


def load_estimation_data() -> Tuple[List[Any], List[InputMarkdown]]:
    """
    Load profiles and discover markdown inputs.

    Returns:
        Tuple of (profiles, markdown_inputs)

    Raises:
        Exception: If loading fails
    """
    # Load profiles
    profiles = load_active_profiles(PROFILES_DIR)
    logger.info(f"Loaded {len(profiles)} profile(s)")

    # Discover markdown inputs
    markdown_inputs = discover_and_parse_markdown_inputs(INPUT_DIR)
    logger.info(f"Found {len(markdown_inputs)} markdown input(s)")

    return profiles, markdown_inputs


def _extract_frame_data(markdown_inputs: List[InputMarkdown]) -> List[Dict[str, Any]]:
    """
    Extract frame data from markdown inputs.

    Args:
        markdown_inputs: List of InputMarkdown objects

    Returns:
        List of dicts with 'name' and 'frames' keys
    """
    frame_data = []
    for md_input in markdown_inputs:
        frame_data.append({
            'name': md_input.md_stem,
            'frames': md_input.num_frames
        })
        logger.info(f"{md_input.md_stem}: {md_input.num_frames} frames")
    return frame_data


def _calculate_profile_costs(
    profile: Dict[str, Any],
    frame_data: List[Dict[str, Any]],
    num_videos: int,
) -> Dict[str, Any]:
    """
    Calculate costs for a single profile.

    Args:
        profile: Profile dictionary
        frame_data: List of frame data dicts
        num_videos: Number of videos for cost-per-video calculation

    Returns:
        Dict with profile cost data
    """
    profile_total_seconds = 0
    duration_list = []

    for item in frame_data:
        adjusted_duration, was_adjusted, _ = process_duration(item['frames'], profile)
        duration_seconds = convert_to_seconds(adjusted_duration, profile[ProfileKeys.DURATION_CONFIG])

        profile_total_seconds += duration_seconds
        duration_list.append({
            'name': item['name'],
            'frames': item['frames'],
            'duration': duration_seconds,
            'adjusted': was_adjusted
        })

    total_cost = calculate_video_cost(profile, profile_total_seconds)
    cost_per_video = total_cost / num_videos if num_videos else 0
    pricing = profile.get('pricing', {})
    cost_per_second = pricing.get('cost_per_second', 0)

    logger.info(f"Profile '{profile['name']}': ${total_cost:.4f} for {profile_total_seconds}s total video")

    return {
        'profile': profile['name'],
        'model': profile['model_id'],
        'cost_per_second': cost_per_second,
        'total_seconds': profile_total_seconds,
        'total_cost': total_cost,
        'cost_per_video': cost_per_video,
        'num_videos': num_videos,
        'duration_list': duration_list
    }


def calculate_all_costs(profiles: List[Dict[str, Any]], markdown_inputs: List[InputMarkdown]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, int]]:
    """
    Calculate costs for all profiles and video durations.

    Args:
        profiles: List of profile dictionaries
        markdown_inputs: List of InputMarkdown objects

    Returns:
        Tuple of (cost_data, duration_list, profile_totals)
        profile_totals is a dict of {profile_name: total_seconds}
    """
    frame_data = _extract_frame_data(markdown_inputs)
    num_videos = len(markdown_inputs)

    cost_data = []
    profile_totals = {}

    for profile in profiles:
        try:
            profile_cost = _calculate_profile_costs(profile, frame_data, num_videos)
            cost_data.append(profile_cost)
            profile_totals[profile['name']] = profile_cost['total_seconds']
        except Exception as e:
            logger.error(f"Failed to calculate cost for profile {profile['name']}: {e}")

    display_duration_list = cost_data[0]['duration_list'] if cost_data else []
    return cost_data, display_duration_list, profile_totals


def generate_cost_report(data: CostReportData) -> Path:
    """
    Generate markdown cost estimation report.

    Args:
        data: CostReportData containing all report data

    Returns:
        Path to generated report
    """
    # Create output directory with timestamp
    timestamp = datetime.now().strftime("%y%m%d_%H%M%S")
    if len(data.cost_data) == 1:
        # Sanitize profile name for filesystem
        profile_suffix = str(data.cost_data[0]['profile']).strip().replace('/', '-').replace(' ', '_')
        dir_name = f"{timestamp}_{profile_suffix}_COST_ESTIMATE"
    else:
        dir_name = f"{timestamp}_COST_ESTIMATE"

    output_dir = OUTPUT_DIR / dir_name
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "cost_estimate.md"

    # Format report content
    report_content = CostReportFormatter.format_report(
        data.cost_data, data.duration_list, data.num_inputs
    )

    # Write to file
    with open(report_path, 'w') as f:
        f.write(report_content)

    return report_path


def estimate_costs() -> None:
    """Calculate and report cost estimates without generating videos."""
    logger.info("Starting cost estimation...")

    try:
        # Load data
        profiles, markdown_inputs = load_estimation_data()

        # Calculate costs
        cost_data, duration_list, profile_totals = calculate_all_costs(profiles, markdown_inputs)

        # Generate report
        report_data = CostReportData(
            cost_data=cost_data,
            duration_list=duration_list,
            profile_totals=profile_totals,
            num_inputs=len(markdown_inputs)
        )
        report_path = generate_cost_report(report_data)

        logger.info(f"Cost estimation report saved to: {report_path}")
        logger.info(f"Cost estimation complete! Report saved to: {report_path}")

    except Exception as e:
        logger.error(f"Cost estimation failed: {e}")
        raise


if __name__ == "__main__":
    estimate_costs()

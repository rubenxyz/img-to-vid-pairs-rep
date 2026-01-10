"""Timestamp handling for markdown filenames and video outputs."""
import re
from datetime import datetime
from pathlib import Path
from typing import Tuple

# Timestamp pattern: YYMMDD_HHMMSS as suffix
TIMESTAMP_PATTERN = re.compile(r'_(\d{6}_\d{6})$')
TIMESTAMP_FORMAT = "%y%m%d_%H%M%S"


def parse_timestamp_from_filename(filename: str) -> Tuple[str, str | None]:
    """
    Parse timestamp from markdown filename if present.

    Args:
        filename: Markdown filename without extension (e.g., "my_video_250110_143000")

    Returns:
        Tuple of (base_name, timestamp_str or None)
        - base_name: Filename without timestamp suffix
        - timestamp_str: Extracted timestamp string (YYMMDD_HHMMSS) or None if not found

    Examples:
        "my_video_250110_143000" → ("my_video", "250110_143000")
        "my_video" → ("my_video", None)
        "test_250110_143000" → ("test", "250110_143000")
    """
    match = TIMESTAMP_PATTERN.search(filename)

    if match:
        timestamp_str = match.group(1)
        base_name = filename[:match.start()]
        return base_name, timestamp_str

    return filename, None


def generate_current_timestamp() -> str:
    """
    Generate current timestamp in YYMMDD_HHMMSS format.

    Returns:
        Timestamp string (e.g., "250110_143022")
    """
    return datetime.now().strftime(TIMESTAMP_FORMAT)


def create_output_filename(md_filename_stem: str, extension: str = ".mp4") -> str:
    """
    Create output filename with updated or added timestamp.

    If markdown filename has a timestamp suffix (YYMMDD_HHMMSS):
        - Replace it with current timestamp
    If markdown filename has no timestamp:
        - Add current timestamp as suffix

    Args:
        md_filename_stem: Markdown filename without .md extension
        extension: File extension to append (default: ".mp4")

    Returns:
        Output filename with timestamp

    Examples:
        "my_video_250110_143000" → "my_video_250110_143022.mp4" (updated)
        "my_video" → "my_video_250110_143022.mp4" (added)
    """
    base_name, old_timestamp = parse_timestamp_from_filename(md_filename_stem)
    current_timestamp = generate_current_timestamp()

    # Always use current timestamp (either replace or add)
    output_name = f"{base_name}_{current_timestamp}{extension}"

    return output_name


def create_run_directory_name() -> str:
    """
    Create run directory name with current timestamp.

    Returns:
        Directory name in format: YYMMDD_HHMMSS_IMG-TO-VIDEO-PAIRS

    Example:
        "250110_143022_IMG-TO-VIDEO-PAIRS"
    """
    timestamp = generate_current_timestamp()
    return f"{timestamp}_IMG-TO-VIDEO-PAIRS"


def validate_timestamp_format(timestamp_str: str) -> bool:
    """
    Validate that timestamp string matches YYMMDD_HHMMSS format.

    Args:
        timestamp_str: Timestamp string to validate

    Returns:
        True if valid format, False otherwise
    """
    if len(timestamp_str) != 13:  # YYMMDD_HHMMSS = 13 chars
        return False

    try:
        datetime.strptime(timestamp_str, TIMESTAMP_FORMAT)
        return True
    except ValueError:
        return False

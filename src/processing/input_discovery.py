"""Input discovery for markdown-based video generation inputs."""
import re
from pathlib import Path
from typing import List
from loguru import logger
from natsort import natsorted

from ..exceptions import InputValidationError
from ..models.markdown_input import InputMarkdown
from ..utils.timestamp_handler import create_output_filename


def discover_markdown_files(input_dir: Path) -> List[Path]:
    """
    Discover all .md files in input directory using natsort.

    Args:
        input_dir: Directory containing markdown input files

    Returns:
        List of markdown file paths sorted by natsort

    Raises:
        FileNotFoundError: If no markdown files found
    """
    md_files = list(input_dir.glob("*.md"))

    if not md_files:
        raise FileNotFoundError(f"No .md files found in {input_dir}")

    return natsorted(md_files)


def extract_url(line: str) -> str:
    """
    Extract URL from raw line or markdown image syntax.
    
    Handles:
    - Raw URL: https://example.com/img.png
    - Markdown image: ![alt](https://example.com/img.png)
    """
    # Check for markdown image: ![...](url)
    # This regex looks for (http...) inside parentheses
    match = re.search(r'\((http[s]?://[^)]+)\)', line)
    if match:
        return match.group(1)
    return line


def validate_image_url(url: str, line_number: int, md_file: Path) -> None:
    """
    Validate that URL is properly formatted.

    Args:
        url: URL string to validate
        line_number: Line number in markdown file (for error messages)
        md_file: Path to markdown file (for error messages)

    Raises:
        InputValidationError: If URL is invalid
    """
    if not (url.startswith("http://") or url.startswith("https://")):
        raise InputValidationError(
            f"Invalid URL on line {line_number} in {md_file.name}: {url}. "
            f"URLs must start with http:// or https://"
        )


def _parse_content(md_file: Path) -> List[str]:
    """
    Read and split markdown file content into non-empty lines.

    Args:
        md_file: Path to markdown file

    Returns:
        List of stripped, non-empty lines

    Raises:
        InputValidationError: If line count is not exactly 4
    """
    content = md_file.read_text().strip()
    lines = [line.strip() for line in content.split('\n') if line.strip()]

    if len(lines) != 4:
        raise InputValidationError(
            f"{md_file.name} has {len(lines)} non-empty line(s). "
            f"Expected exactly 4 non-empty lines: prompt, num_frames, start_image_url, end_image_url"
        )
    return lines


def _validate_prompt(prompt: str, md_file: Path) -> None:
    """
    Validate prompt line is non-empty.

    Args:
        prompt: Prompt text (already stripped)
        md_file: Path to markdown file for error messages

    Raises:
        InputValidationError: If prompt is empty
    """
    if not prompt:
        raise InputValidationError(f"Line 1 (prompt) is empty in {md_file.name}")


def _validate_num_frames(num_frames_str: str, md_file: Path) -> int:
    """
    Validate and parse num_frames line.

    Args:
        num_frames_str: String representation of frame count
        md_file: Path to markdown file for error messages

    Returns:
        Validated positive integer

    Raises:
        InputValidationError: If not a valid positive integer
    """
    try:
        num_frames = int(num_frames_str)
        if num_frames < 1:
            raise InputValidationError(
                f"num_frames must be at least 1, got {num_frames} in {md_file.name}"
            )
        return num_frames
    except ValueError:
        raise InputValidationError(
            f"Line 2 (num_frames) must be an integer, got '{num_frames_str}' in {md_file.name}"
        )


def _validate_image_urls(start_url: str, end_url: str, md_file: Path) -> None:
    """
    Validate both image URLs are present and properly formatted.

    Args:
        start_url: Start image URL
        end_url: End image URL
        md_file: Path to markdown file for error messages

    Raises:
        InputValidationError: If URLs are invalid
    """
    if not start_url:
        raise InputValidationError(f"Line 3 (start_image_url) is empty/invalid in {md_file.name}")
    validate_image_url(start_url, 3, md_file)

    if not end_url:
        raise InputValidationError(f"Line 4 (end_image_url) is empty/invalid in {md_file.name}")
    validate_image_url(end_url, 4, md_file)


def _create_output_name(md_file: Path) -> str:
    """
    Create timestamped output base name from markdown filename.

    Args:
        md_file: Path to markdown file

    Returns:
        Output base name with current timestamp
    """
    md_stem = md_file.stem
    output_base_name = create_output_filename(md_stem, extension="")
    return output_base_name.rstrip('.')


def parse_markdown_file(md_file: Path) -> InputMarkdown:
    """
    Parse markdown file with validation.

    Allows blank lines between inputs.
    Expected content (ignoring blank lines):
        Line 1: Motion prompt (non-empty text)
        Line 2: num_frames (positive integer)
        Line 3: Start image URL (raw or embedded markdown image)
        Line 4: End image URL (raw or embedded markdown image)
        Must have exactly 4 non-empty lines.

    Args:
        md_file: Path to markdown file

    Returns:
        InputMarkdown object with parsed data

    Raises:
        InputValidationError: If file format is invalid
    """
    try:
        lines = _parse_content(md_file)

        prompt = lines[0]
        num_frames_str = lines[1]
        start_image_url = extract_url(lines[2])
        end_image_url = extract_url(lines[3])

        _validate_prompt(prompt, md_file)
        num_frames = _validate_num_frames(num_frames_str, md_file)
        _validate_image_urls(start_image_url, end_image_url, md_file)

        output_base_name = _create_output_name(md_file)

        logger.debug(
            f"Parsed {md_file.name}: prompt='{prompt[:40]}...', "
            f"frames={num_frames}, output={output_base_name}"
        )

        return InputMarkdown(
            md_file=md_file,
            md_stem=md_file.stem,
            prompt=prompt,
            num_frames=num_frames,
            start_image_url=start_image_url,
            end_image_url=end_image_url,
            output_base_name=output_base_name
        )

    except InputValidationError:
        raise
    except Exception as e:
        raise InputValidationError(
            f"Failed to parse {md_file.name}: {str(e)}"
        )


def discover_and_parse_markdown_inputs(input_dir: Path) -> List[InputMarkdown]:
    """
    Discover and parse all markdown input files.

    Args:
        input_dir: Directory containing markdown input files

    Returns:
        List of InputMarkdown objects sorted by natsort

    Raises:
        FileNotFoundError: If no markdown files found
        InputValidationError: If any file has invalid format
    """
    md_files = discover_markdown_files(input_dir)

    parsed_inputs = []
    for md_file in md_files:
        parsed_input = parse_markdown_file(md_file)
        parsed_inputs.append(parsed_input)

    logger.info(f"Discovered and parsed {len(parsed_inputs)} markdown input(s)")

    return parsed_inputs

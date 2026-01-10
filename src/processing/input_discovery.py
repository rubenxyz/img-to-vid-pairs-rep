"""Input discovery for markdown-based video generation inputs."""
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


def parse_markdown_file(md_file: Path) -> InputMarkdown:
    """
    Parse markdown file with strict 4-line format validation.

    Expected format:
        Line 1: Motion prompt (non-empty text)
        Line 2: num_frames (positive integer)
        Line 3: Start image URL (http/https)
        Line 4: End image URL (http/https)
        No Line 5 (file must have exactly 4 lines)

    Args:
        md_file: Path to markdown file

    Returns:
        InputMarkdown object with parsed data

    Raises:
        InputValidationError: If file format is invalid
    """
    try:
        content = md_file.read_text().strip()
        lines = content.split('\n')

        # Strict validation: must have exactly 4 lines
        if len(lines) < 4:
            raise InputValidationError(
                f"{md_file.name} has only {len(lines)} line(s). "
                f"Expected exactly 4 lines: prompt, num_frames, start_image_url, end_image_url"
            )
        elif len(lines) > 4:
            raise InputValidationError(
                f"{md_file.name} has {len(lines)} lines. "
                f"Expected exactly 4 lines. No extra lines allowed."
            )

        # Parse each line
        prompt = lines[0].strip()
        num_frames_str = lines[1].strip()
        start_image_url = lines[2].strip()
        end_image_url = lines[3].strip()

        # Validate prompt (line 1)
        if not prompt:
            raise InputValidationError(
                f"Line 1 (prompt) is empty in {md_file.name}"
            )

        # Check if prompt spans multiple lines (contains \n after strip of whole content)
        if '\n' in lines[0]:
            raise InputValidationError(
                f"Line 1 (prompt) contains line breaks in {md_file.name}. "
                f"Prompt must be a single line."
            )

        # Validate num_frames (line 2)
        if not num_frames_str:
            raise InputValidationError(
                f"Line 2 (num_frames) is empty in {md_file.name}"
            )

        try:
            num_frames = int(num_frames_str)
            if num_frames < 1:
                raise InputValidationError(
                    f"num_frames must be at least 1, got {num_frames} in {md_file.name}"
                )
        except ValueError:
            raise InputValidationError(
                f"Line 2 (num_frames) must be an integer, got '{num_frames_str}' in {md_file.name}"
            )

        # Validate start image URL (line 3)
        if not start_image_url:
            raise InputValidationError(
                f"Line 3 (start_image_url) is empty in {md_file.name}"
            )
        validate_image_url(start_image_url, 3, md_file)

        # Validate end image URL (line 4)
        if not end_image_url:
            raise InputValidationError(
                f"Line 4 (end_image_url) is empty in {md_file.name}"
            )
        validate_image_url(end_image_url, 4, md_file)

        # Create output filename with timestamp
        md_stem = md_file.stem  # Filename without .md extension
        output_base_name = create_output_filename(md_stem, extension="")  # No extension yet
        output_base_name = output_base_name.rstrip('.')  # Remove trailing dot if any

        logger.debug(
            f"Parsed {md_file.name}: prompt='{prompt[:40]}...', "
            f"frames={num_frames}, output={output_base_name}"
        )

        return InputMarkdown(
            md_file=md_file,
            md_stem=md_stem,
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

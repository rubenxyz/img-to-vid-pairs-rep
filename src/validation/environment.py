"""Environment and directory validation utilities."""
from pathlib import Path
from loguru import logger

from ..auth import authenticate
from ..exceptions import AuthenticationError, InputValidationError


def validate_environment() -> str:
    """
    Validate environment and authentication.

    Returns:
        API key if authentication successful

    Raises:
        AuthenticationError: If authentication fails
    """
    logger.info("Starting image-to-video generation")

    api_key = authenticate()
    if not api_key:
        logger.error("No API key found")
        raise AuthenticationError("No API key found. Please set REPLICATE_API_TOKEN environment variable.")

    return api_key


def validate_input_directories(input_dir: Path, profiles_dir: Path) -> None:
    """
    Validate that all required input directories contain files.

    Args:
        input_dir: Directory containing markdown input files
        profiles_dir: Directory containing profile YAML files

    Raises:
        InputValidationError: If any required directory is empty
    """
    # Check for markdown files
    md_files = list(input_dir.glob("*.md"))
    if not md_files:
        error_msg = f"No markdown (.md) files found in {input_dir}"
        logger.error(error_msg)
        raise InputValidationError(error_msg)

    # Check for profiles
    yaml_files = list(profiles_dir.glob("*.yaml")) + list(profiles_dir.glob("*.yml"))
    if not yaml_files:
        error_msg = f"No profile files found in {profiles_dir}"
        logger.error(error_msg)
        raise InputValidationError(error_msg)

    logger.info(f"Found {len(md_files)} markdown input(s) and {len(yaml_files)} profile(s)")
    logger.info("All input directories validated successfully")

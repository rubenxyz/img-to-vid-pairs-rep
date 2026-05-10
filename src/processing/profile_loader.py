"""Profile loading utilities."""

import sys
import yaml
from pathlib import Path
from typing import Dict, List, Any, Optional
from loguru import logger
from natsort import natsorted

from .profile_validator import ProfileValidator
from ..exceptions import ProfileValidationError
from ..models.profile import PathConfig


def find_yaml_files(profiles_dir: Path) -> List[Path]:
    """Find all YAML files in the profiles directory."""
    yaml_files = list(profiles_dir.glob("*.yaml"))
    yaml_files.extend(profiles_dir.glob("*.yml"))
    return yaml_files


def validate_custom_paths(
    paths_config: Optional[Dict[str, Any]], profile_name: str
) -> Optional[PathConfig]:
    """
    Validate and parse custom paths configuration.

    Args:
        paths_config: Dictionary with 'input' and/or 'output' path strings
        profile_name: Name of profile for error messages

    Returns:
        PathConfig object with validated Path objects, or None if not configured

    Raises:
        ProfileValidationError: If a configured path doesn't exist or is inaccessible
    """
    if paths_config is None:
        return None

    path_config = PathConfig()

    # Validate input path
    input_path_str = paths_config.get("input")
    if input_path_str:
        input_path = Path(input_path_str)
        if not input_path.exists():
            logger.error(
                f"Profile '{profile_name}': Custom input path does not exist: {input_path}"
            )
            logger.error(
                f"Please create the directory or remove the path from configuration"
            )
            sys.exit(1)
        if not input_path.is_dir():
            logger.error(
                f"Profile '{profile_name}': Custom input path is not a directory: {input_path}"
            )
            sys.exit(1)
        path_config.input = input_path
        logger.info(f"Using custom input path: {input_path}")

    # Validate output path
    output_path_str = paths_config.get("output")
    if output_path_str:
        output_path = Path(output_path_str)
        # For output path, we validate the parent directory exists and is writable
        parent_dir = output_path.parent
        if not parent_dir.exists():
            logger.error(
                f"Profile '{profile_name}': Custom output path parent directory does not exist: {parent_dir}"
            )
            logger.error(
                f"Please create the parent directory or remove the path from configuration"
            )
            sys.exit(1)
        if not parent_dir.is_dir():
            logger.error(
                f"Profile '{profile_name}': Custom output path parent is not a directory: {parent_dir}"
            )
            sys.exit(1)
        path_config.output = output_path
        logger.info(f"Using custom output path: {output_path}")

    return path_config


def load_single_profile(yaml_file: Path) -> Dict[str, Any]:
    """Load and validate a single profile from YAML file."""
    with open(yaml_file, "r") as f:
        profile_data = yaml.safe_load(f) or {}

    profile_name = yaml_file.stem
    validator = ProfileValidator()

    # Validate all sections
    model_section = validator.validate_model_section(profile_data, yaml_file)
    pricing = validator.validate_pricing_section(profile_data, yaml_file)
    duration_config = validator.validate_duration_section(profile_data, yaml_file)
    params = validator.validate_params_section(profile_data, yaml_file)

    # Validate image pair parameters (required for dual-image video generation)
    start_image_param, end_image_param = validator.validate_image_pair_params(
        profile_data, yaml_file
    )

    # Extract optional prompt_suffix with validation
    prompt_suffix = profile_data.get("prompt_suffix", None)
    if prompt_suffix is not None:
        if isinstance(prompt_suffix, str):
            prompt_suffix = prompt_suffix.strip()
            if prompt_suffix == "":
                raise ProfileValidationError(
                    f"Profile {profile_name}: prompt_suffix cannot be empty string. "
                    "Use None or omit the field if no suffix needed."
                )
        else:
            prompt_suffix = None

    # Extract optional project name
    project = profile_data.get("project", None)
    if project is not None and not isinstance(project, str):
        project = None

    # Extract and validate custom paths
    paths_config = profile_data.get("paths")
    path_config = validate_custom_paths(paths_config, profile_name)

    # Build profile dictionary
    profile = {
        "name": profile_name,
        "model_id": model_section["endpoint"],
        "nickname": model_section.get("code-nickname", profile_name),
        "pricing": pricing,
        "parameters": params,
        "duration_config": duration_config,
        "start_image_url_param": start_image_param,
        "end_image_url_param": end_image_param,
        "project": project,
        "paths": path_config,
        "prompt_suffix": prompt_suffix,
    }

    logger.info(
        f"Loaded profile: {profile_name} (endpoint: {model_section['endpoint']})"
    )
    return profile


def load_active_profiles(profiles_dir: Path) -> List[Dict[str, Any]]:
    """
    Load all active video profiles from YAML files.

    Args:
        profiles_dir: Directory containing profile YAML files

    Returns:
        List of profile dictionaries with name, model endpoint, pricing, and parameters

    Raises:
        FileNotFoundError: If profiles directory doesn't exist
        ProfileValidationError: If no profiles found or invalid format
    """
    if not profiles_dir.exists():
        raise FileNotFoundError(f"Profiles directory not found: {profiles_dir}")

    yaml_files = find_yaml_files(profiles_dir)

    if not yaml_files:
        raise ProfileValidationError(f"No profile files found in {profiles_dir}")

    active_profiles = []

    for yaml_file in natsorted(yaml_files):
        try:
            profile = load_single_profile(yaml_file)
            active_profiles.append(profile)
        except yaml.YAMLError as e:
            logger.error(f"Invalid YAML in {yaml_file}: {e}")
            raise

    if not active_profiles:
        raise ProfileValidationError(
            "No profiles found. Check your profile files in USER-FILES/03.PROFILES/"
        )

    logger.info(f"Loaded {len(active_profiles)} profiles")
    return active_profiles

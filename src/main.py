"""Main entry point for image-to-video generation."""

import sys
from pathlib import Path
from loguru import logger

from .api.client import ReplicateClient
from .config.settings import INPUT_DIR, PROFILES_DIR, OUTPUT_DIR
from .processing.processor import process_matrix
from .processing.profile_loader import load_active_profiles
from .models.processing import ProcessingContext
from .output.reporter import create_success_report, create_cost_report
from .output.cleanup import cleanup_output_directory

# Lazy import for adjustments_reporter - only loaded when needed
from .utils.logging import setup_logging
from .validation.environment import validate_environment, validate_input_directories
from .exceptions import VideoGenerationError, AuthenticationError, InputValidationError


def main() -> int:
    """Main entry point for image-to-video generation."""

    # Setup logging
    setup_logging()

    try:
        # Validate environment and authenticate
        api_key = validate_environment()

        # Validate input directories
        validate_input_directories(INPUT_DIR, PROFILES_DIR)

        # Initialize client
        client = ReplicateClient(api_token=api_key)

        # Process markdown inputs with progress bar
        logger.info("Starting video generation processing")

        # Load active profiles to determine custom paths
        active_profiles = load_active_profiles(PROFILES_DIR)
        if len(active_profiles) != 1:
            logger.error(
                f"Expected exactly 1 active profile, found {len(active_profiles)}. "
                f"Please ensure only one .yaml file exists in {PROFILES_DIR}"
            )
            return 5

        profile = active_profiles[0]
        logger.info(f"Loaded video profile: {profile['name']}")

        # Display project name if configured
        project_name = profile.get("project")
        if project_name:
            logger.info(f"Project: {project_name}")

        # Determine input and output paths from profile or use defaults
        path_config = profile.get("paths")
        if path_config and path_config.input:
            input_dir = path_config.input
        else:
            input_dir = INPUT_DIR

        if path_config and path_config.output:
            output_dir = path_config.output
        else:
            output_dir = OUTPUT_DIR

        # Create processing context with resolved paths
        context = ProcessingContext(
            client=client,
            input_dir=input_dir,
            profiles_dir=PROFILES_DIR,
            output_dir=output_dir,
        )

        # Process markdown inputs (pass profile to avoid reloading)
        results = process_matrix(context, profile)

        # Generate reports
        output_dir = results["output_dir"]
        create_success_report(results, output_dir)
        create_cost_report(results, output_dir)

        # Create adjustments report if there were any (lazy load)
        if results.get("adjustments"):
            from .reporting.adjustments_reporter import create_adjustments_report

            create_adjustments_report(
                adjustments=results["adjustments"],
                output_dir=output_dir,
                total_processed=results["total"],
            )

        # Cleanup output directory (zip logs/markdowns and trash originals)
        cleanup_output_directory(output_dir)

        logger.success(f"✅ Completed: {results['success']}/{results['total']} videos")
        logger.info(f"Total cost: ${results['cost']:.2f}")
        logger.info(f"Output directory: {output_dir}")

        return 0

    except KeyboardInterrupt:
        logger.warning("Interrupted by user")
        return 130
    except AuthenticationError as e:
        logger.error(f"Authentication failed: {e}")
        return 2
    except InputValidationError as e:
        logger.error(f"Input validation failed: {e}")
        return 3
    except VideoGenerationError as e:
        logger.error(f"Video generation error: {e}")
        return 4
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        logger.exception("Full traceback:")
        return 1


if __name__ == "__main__":
    sys.exit(main())

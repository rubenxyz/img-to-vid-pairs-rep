"""Video processor for handling single video generation."""
from pathlib import Path
from typing import Dict, Any, Tuple
from loguru import logger

from ..models.markdown_input import InputMarkdown
from ..models.generation import GenerationContext
from ..config.profile_constants import ProfileKeys
from .output_generator import save_generation_files
from .duration_handler import process_duration, get_duration_parameter_name, should_include_fps
from .generation_logger import log_generation_start, log_generation_complete
from .video_generator import VideoGenerator


class VideoProcessor:
    """Processes single video generation with clear separation of concerns."""

    def __init__(self, client, profile: Dict[str, Any], run_dir: Path):
        """
        Initialize video processor.

        Args:
            client: Replicate API client
            profile: Profile configuration
            run_dir: Output directory for this run
        """
        self.profile = profile
        self.run_dir = run_dir
        self.generator = VideoGenerator(client, profile, run_dir)

    @property
    def duration_config(self) -> Dict[str, Any]:
        """Access duration configuration from profile."""
        return self.profile[ProfileKeys.DURATION_CONFIG]

    def process(self, md_input: InputMarkdown) -> Tuple[float, Dict[str, Any]]:
        """
        Process a single video generation from markdown input.

        Args:
            md_input: InputMarkdown with parsed data

        Returns:
            Tuple of (cost, adjustment_info)

        Raises:
            Exception: On generation failure
        """
        logger.info(f"Processing: {md_input.md_filename}")

        try:
            original_prompt = md_input.prompt
            final_prompt = self._apply_prompt_suffix(md_input.prompt)

            params, adjustment_info = self._prepare_params(md_input.num_frames)

            log_generation_start(
                md_input.md_filename, self.profile, final_prompt,
                md_input.start_image_url, md_input.end_image_url,
                md_input.num_frames, params
            )

            result = self.generator.generate(md_input, final_prompt, params)

            video_cost = self.generator.calculate_cost(params, md_input)

            context = self._create_generation_context(
                md_input, original_prompt, final_prompt, params,
                result.video_url, result.video_path, video_cost, adjustment_info
            )

            save_generation_files(context, md_input)

            log_generation_complete(result.video_path, video_cost)

            return video_cost, adjustment_info

        except Exception as e:
            logger.error(f"Failed: {md_input.md_filename} + {self.profile['name']}: {e}")
            raise

    def _apply_prompt_suffix(self, prompt: str) -> str:
        """
        Apply prompt suffix if configured in profile.

        Args:
            prompt: Original prompt text

        Returns:
            Prompt with suffix applied if configured
        """
        prompt_suffix = self.profile.get(ProfileKeys.PROMPT_SUFFIX)
        if prompt_suffix:
            logger.info(f"Applied prompt suffix: {prompt_suffix}")
            return f"{prompt}{prompt_suffix}"
        return prompt

    def _prepare_params(self, num_frames: int) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Prepare API parameters with duration handling.

        Args:
            num_frames: Number of frames requested

        Returns:
            Tuple of (params, adjustment_info)
        """
        params = self.profile[ProfileKeys.PARAMETERS].copy()

        adjusted_duration, was_adjusted, adjustment_info = process_duration(
            num_frames, self.profile
        )

        param_name = get_duration_parameter_name(self.profile)
        params[param_name] = adjusted_duration

        if should_include_fps(self.profile):
            params['fps'] = self.duration_config['fps']

        return params, adjustment_info

    def _create_generation_context(
        self,
        md_input: InputMarkdown,
        original_prompt: str,
        final_prompt: str,
        params: Dict[str, Any],
        video_url: str,
        video_path: Path,
        cost: float,
        adjustment_info: Dict[str, Any]
    ) -> GenerationContext:
        """
        Create generation context for documentation.

        Args:
            md_input: Input markdown data
            original_prompt: Original prompt without suffix
            final_prompt: Final prompt with suffix applied
            params: Generation parameters
            video_url: URL of generated video
            video_path: Local path to downloaded video
            cost: Generation cost
            adjustment_info: Duration adjustment info

        Returns:
            GenerationContext for file saving
        """
        return GenerationContext(
            source_file=md_input.md_file,
            output_dir=self.run_dir,
            prompt=final_prompt,
            start_image_url=md_input.start_image_url,
            end_image_url=md_input.end_image_url,
            num_frames=md_input.num_frames,
            profile=self.profile,
            params=params,
            video_url=video_url,
            video_path=video_path,
            cost=cost,
            adjustment_info=adjustment_info,
            original_prompt=original_prompt
        )

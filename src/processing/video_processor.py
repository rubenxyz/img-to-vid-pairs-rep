"""Video processor for handling single video generation."""
from pathlib import Path
from typing import Dict, Any, Tuple
from loguru import logger

from ..api.client import ReplicateClient
from ..models.markdown_input import InputMarkdown
from ..models.generation import GenerationContext
from ..models.video_request import VideoGenerationRequest, VideoGenerationResult
from ..config.profile_constants import ProfileKeys
from .cost_calculator import calculate_video_cost
from .output_generator import save_generation_files
from .duration_handler import process_duration, get_duration_parameter_name, should_include_fps, convert_to_seconds
from .generation_logger import log_generation_start, log_generation_complete


class VideoProcessor:
    """Processes single video generation with clear separation of concerns."""

    def __init__(self, client: ReplicateClient, profile: Dict[str, Any], run_dir: Path):
        """
        Initialize video processor.

        Args:
            client: Replicate API client
            profile: Profile configuration
            run_dir: Output directory for this run
        """
        self.client = client
        self.profile = profile
        self.run_dir = run_dir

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
            # Apply prompt suffix if configured
            original_prompt = md_input.prompt
            final_prompt = self._apply_prompt_suffix(md_input.prompt)

            # Prepare parameters with duration handling
            params, adjustment_info = self._prepare_params(md_input.num_frames)

            # Log generation start
            log_generation_start(
                md_input.md_filename, self.profile, final_prompt,
                md_input.start_image_url, md_input.end_image_url,
                md_input.num_frames, params
            )

            # Generate and download video
            result = self._generate_video(md_input, final_prompt, params)

            # Calculate cost
            video_cost = self._calculate_cost(params, md_input)

            # Create generation context
            context = self._create_generation_context(
                md_input, original_prompt, final_prompt, params,
                result.video_url, result.video_path, video_cost, adjustment_info
            )

            # Save documentation files
            save_generation_files(context, md_input)

            # Log completion
            log_generation_complete(result.video_path, video_cost)

            return video_cost, adjustment_info

        except Exception as e:
            logger.error(f"Failed: {md_input.md_filename} + {self.profile['name']}: {e}")
            raise  # Fail-fast philosophy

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

        # Process duration based on profile configuration
        adjusted_duration, was_adjusted, adjustment_info = process_duration(
            num_frames, self.profile
        )

        # Get the correct parameter name from profile
        param_name = get_duration_parameter_name(self.profile)
        params[param_name] = adjusted_duration

        # Include fps if needed by the model
        if should_include_fps(self.profile):
            params['fps'] = self.profile[ProfileKeys.DURATION_CONFIG]['fps']

        return params, adjustment_info

    def _generate_video(
        self, md_input: InputMarkdown, prompt: str, params: Dict[str, Any]
    ) -> VideoGenerationResult:
        """
        Generate and download video.

        Args:
            md_input: Input markdown data
            prompt: Final prompt with suffix applied
            params: Generation parameters

        Returns:
            VideoGenerationResult with URL and path
        """
        from .video_downloader import download_video

        # Create generation request
        request = VideoGenerationRequest(
            client=self.client,
            profile=self.profile,
            start_image_url=md_input.start_image_url,
            end_image_url=md_input.end_image_url,
            prompt=prompt,
            params=params,
            run_dir=self.run_dir,
            output_base_name=md_input.output_base_name
        )

        # Generate video using Replicate API
        video_url = self.client.generate_video(
            model_name=self.profile[ProfileKeys.MODEL_ID],
            start_image_url=request.start_image_url,
            end_image_url=request.end_image_url,
            prompt=request.prompt,
            params=request.params,
            start_image_param=self.profile[ProfileKeys.START_IMAGE_PARAM],
            end_image_param=self.profile[ProfileKeys.END_IMAGE_PARAM]
        )

        if not video_url:
            raise Exception(f"Failed to generate video for {md_input.output_base_name}")

        # Download video
        video_path = self.run_dir / f"{md_input.output_base_name}.mp4"
        download_video(video_url, video_path)

        return VideoGenerationResult(video_url=video_url, video_path=video_path)

    def _calculate_cost(self, params: Dict[str, Any], md_input: InputMarkdown) -> float:
        """
        Calculate video generation cost.

        Args:
            params: Generation parameters
            md_input: Input markdown data

        Returns:
            Cost in dollars
        """
        # Get duration from params
        param_name = self.profile[ProfileKeys.DURATION_CONFIG][ProfileKeys.DURATION_PARAM_NAME]
        video_duration = params.get(param_name, md_input.num_frames)

        # Convert to seconds if needed
        video_duration_seconds = convert_to_seconds(
            video_duration, self.profile[ProfileKeys.DURATION_CONFIG]
        )

        return calculate_video_cost(self.profile, video_duration_seconds)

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
            prompt_file=md_input.md_file,
            image_url_file=md_input.md_file,
            num_frames_file=md_input.md_file,
            output_dir=self.run_dir,
            prompt=final_prompt,
            image_url=md_input.start_image_url,
            num_frames=md_input.num_frames,
            profile=self.profile,
            params=params,
            video_url=video_url,
            video_path=video_path,
            cost=cost,
            adjustment_info=adjustment_info,
            original_prompt=original_prompt
        )

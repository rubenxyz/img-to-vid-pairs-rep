"""Video generator for API calls and cost calculation."""
from pathlib import Path
from typing import Dict, Any

from ..api.client import ReplicateClient
from ..models.markdown_input import InputMarkdown
from ..models.video_request import VideoGenerationResult
from ..config.profile_constants import ProfileKeys
from .cost_calculator import calculate_video_cost
from .duration_handler import convert_to_seconds
from .video_downloader import download_video


class VideoGenerator:
    """Handles video generation API calls and cost calculation."""

    def __init__(self, client: ReplicateClient, profile: Dict[str, Any], run_dir: Path):
        """
        Initialize video generator.

        Args:
            client: Replicate API client
            profile: Profile configuration
            run_dir: Output directory for this run
        """
        self.client = client
        self.profile = profile
        self.run_dir = run_dir

    @property
    def duration_config(self) -> Dict[str, Any]:
        """Access duration configuration from profile."""
        return self.profile[ProfileKeys.DURATION_CONFIG]

    def generate(self, md_input: InputMarkdown, prompt: str, params: Dict[str, Any]) -> VideoGenerationResult:
        """
        Generate and download video.

        Args:
            md_input: Input markdown data
            prompt: Final prompt with suffix applied
            params: Generation parameters

        Returns:
            VideoGenerationResult with URL and path
        """
        video_url = self.client.generate_video(
            model_name=self.profile[ProfileKeys.MODEL_ID],
            start_image_url=md_input.start_image_url,
            end_image_url=md_input.end_image_url,
            prompt=prompt,
            params=params,
            start_image_param=self.profile[ProfileKeys.START_IMAGE_PARAM],
            end_image_param=self.profile[ProfileKeys.END_IMAGE_PARAM]
        )

        if not video_url:
            raise Exception(f"Failed to generate video for {md_input.output_base_name}")

        video_path = self.run_dir / f"{md_input.output_base_name}.mp4"
        download_video(video_url, video_path)

        return VideoGenerationResult(video_url=video_url, video_path=video_path)

    def calculate_cost(self, params: Dict[str, Any], md_input: InputMarkdown) -> float:
        """
        Calculate video generation cost.

        Args:
            params: Generation parameters
            md_input: Input markdown data

        Returns:
            Cost in dollars
        """
        param_name = self.duration_config[ProfileKeys.DURATION_PARAM_NAME]
        video_duration = params.get(param_name, md_input.num_frames)

        video_duration_seconds = convert_to_seconds(video_duration, self.duration_config)

        return calculate_video_cost(self.profile, video_duration_seconds)

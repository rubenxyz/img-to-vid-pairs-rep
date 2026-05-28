"""JSON payload generation for video documentation."""
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional


class JSONGenerator:
    """Generator for JSON payloads and documentation."""

    @staticmethod
    def create_payload(profile: Dict[str, Any], start_image_url: str, prompt: str,
                       params: Dict[str, Any], video_url: str, video_path: Path,
                       source_file: Path, adjustment_info: Optional[Dict[str, Any]] = None,
                       original_prompt: Optional[str] = None) -> Dict[str, Any]:
        """
        Create JSON payload for documentation.

        Args:
            profile: Profile configuration dictionary
            start_image_url: Start image URL
            prompt: Motion prompt text
            params: Generation parameters
            video_url: Generated video URL
            video_path: Local video file path
            source_file: Path to source markdown file
            adjustment_info: Optional duration adjustment information
            original_prompt: Original prompt before suffix application (if any)

        Returns:
            Dictionary containing complete generation payload
        """
        request_data = {
            "start_image_url": start_image_url,
            "prompt": prompt,
            **params
        }

        if original_prompt and original_prompt != prompt:
            request_data["original_prompt"] = original_prompt
            request_data["prompt_suffix_applied"] = profile.get('prompt_suffix')

        payload = {
            "timestamp": datetime.now().isoformat(),
            "model": profile['model_id'],
            "profile_name": profile['name'],
            "duration_config": profile.get('duration_config', {}),
            "request": request_data,
            "response": {
                "video_url": video_url,
                "local_path": str(video_path)
            },
            "source_files": {
                "source_file": str(source_file),
            }
        }

        if adjustment_info and adjustment_info.get('reason'):
            payload['duration_adjustment'] = adjustment_info

        return payload

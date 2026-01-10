"""Video generation request and result models."""
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any

from ..api.client import ReplicateClient


@dataclass
class VideoGenerationRequest:
    """Encapsulates all data needed for video generation."""
    client: ReplicateClient
    profile: Dict[str, Any]
    start_image_url: str
    end_image_url: str
    prompt: str
    params: Dict[str, Any]
    run_dir: Path
    output_base_name: str


@dataclass
class VideoGenerationResult:
    """Result of video generation operation."""
    video_url: str
    video_path: Path

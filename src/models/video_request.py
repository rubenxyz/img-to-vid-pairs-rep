"""Video generation request and result models."""
from dataclasses import dataclass
from pathlib import Path


@dataclass
class VideoGenerationResult:
    """Result of video generation operation."""
    video_url: str
    video_path: Path

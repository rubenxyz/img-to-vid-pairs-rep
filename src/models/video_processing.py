"""Video request model for async API calls."""
from dataclasses import dataclass
from typing import Dict, Any, Optional


@dataclass
class VideoRequest:
    """Request data for video generation."""
    model_name: str
    start_image_url: str
    end_image_url: str
    prompt: str
    params: Dict[str, Any]
    progress_callback: Optional[Any] = None
    start_image_param: str = "start_image"
    end_image_param: str = "end_image"
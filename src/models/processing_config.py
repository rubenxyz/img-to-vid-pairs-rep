"""Processing configuration for batch video generation."""
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, List

from ..api.client import ReplicateClient
from .markdown_input import InputMarkdown


@dataclass
class ProcessingConfig:
    """Configuration for a video processing run."""
    client: ReplicateClient
    markdown_inputs: List[InputMarkdown]
    profile: Dict[str, Any]
    run_dir: Path

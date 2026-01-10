"""Processing configuration for batch video generation."""
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, List, Optional
from rich.progress import Progress

from ..api.client import ReplicateClient
from .markdown_input import InputMarkdown


@dataclass
class ProcessingConfig:
    """Configuration for processing multiple videos."""
    client: ReplicateClient
    markdown_inputs: List[InputMarkdown]
    profile: Dict[str, Any]
    run_dir: Path
    progress: Optional[Progress] = None

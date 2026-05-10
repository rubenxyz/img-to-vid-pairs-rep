"""Video profile model."""

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, Optional


@dataclass
class PathConfig:
    """Custom paths configuration for a profile."""

    input: Optional[Path] = None
    output: Optional[Path] = None


@dataclass
class VideoProfile:
    """Video generation profile configuration."""

    name: str
    model_id: str
    nickname: str
    pricing: Dict[str, float]
    parameters: Dict[str, Any]
    start_image_url: str
    end_image_url: str
    project: Optional[str] = None
    paths: Optional[PathConfig] = None
    prompt_suffix: Optional[str] = None

    def apply_prompt_suffix(self, prompt: str) -> tuple[str, str]:
        """
        Apply suffix to prompt if configured.

        Args:
            prompt: Original prompt text

        Returns:
            Tuple of (original_prompt, final_prompt)
            If no suffix configured, both values are identical.
        """
        original = prompt
        if self.prompt_suffix:
            final = f"{prompt}{self.prompt_suffix}"
            return original, final
        return original, original

"""Input markdown model for video generation."""
from dataclasses import dataclass
from pathlib import Path


@dataclass
class InputMarkdown:
    """
    Parsed markdown input file for video generation.

    Markdown format (4 non-empty lines):
        Line 1: Motion prompt (text)
        Line 2: num_frames (integer)
        Line 3: Start image URL (raw URL or markdown image ![alt](url))
        Line 4: End image URL (raw URL or markdown image ![alt](url))
        
    Blank lines and whitespace-only lines are ignored.
    """
    md_file: Path              # Path to markdown file
    md_stem: str               # Filename without .md extension
    prompt: str                # Motion prompt (line 1)
    num_frames: int            # Number of frames (line 2)
    start_image_url: str       # Start image URL (line 3)
    end_image_url: str         # End image URL (line 4)
    output_base_name: str      # Base name for output files (with timestamp)

    @property
    def md_filename(self) -> str:
        """Return markdown filename with extension."""
        return self.md_file.name

    def __str__(self) -> str:
        """String representation for logging."""
        return (
            f"InputMarkdown(file={self.md_filename}, "
            f"prompt='{self.prompt[:40]}...', "
            f"frames={self.num_frames}, "
            f"output={self.output_base_name})"
        )

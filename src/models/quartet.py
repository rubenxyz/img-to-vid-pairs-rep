"""Input quartet model."""
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator


@dataclass
class InputQuartet:
    """Input file quartet for video generation with image pairs."""
    prompt_file: Path
    image_folder: Path
    start_image_file: Path
    end_image_file: Path
    num_frames_file: Path
    
    def __iter__(self) -> Iterator[Path]:
        """Allow unpacking of quartet."""
        return iter((self.prompt_file, self.image_folder, self.start_image_file, 
                    self.end_image_file, self.num_frames_file))
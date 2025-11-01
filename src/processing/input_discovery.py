"""Input discovery for quartet pattern (prompt + image_pair + num_frames)."""
from pathlib import Path
from typing import List, Tuple
from loguru import logger
from natsort import natsorted

from ..config.settings import EXPECTED_IMAGE_FILES_PER_FOLDER
from ..exceptions import InputValidationError
from ..models.quartet import InputQuartet


def discover_image_folders(image_url_dir: Path) -> List[Path]:
    """
    Discover all folders in IMAGE_URL directory using natsort.
    
    Args:
        image_url_dir: Directory containing image pair folders
        
    Returns:
        List of folder paths sorted by natsort
        
    Raises:
        FileNotFoundError: If no folders found
    """
    folders = [d for d in image_url_dir.iterdir() if d.is_dir()]
    
    if not folders:
        raise FileNotFoundError(f"No folders found in {image_url_dir}")
    
    return natsorted(folders)


def validate_image_folder(folder: Path) -> Tuple[Path, Path]:
    """
    Validate folder contains exactly 2 .txt files and return them.
    
    Args:
        folder: Folder path to validate
        
    Returns:
        Tuple of (start_image_file, end_image_file) in natsorted order
        
    Raises:
        InputValidationError: If folder doesn't contain exactly 2 .txt files
    """
    image_files = list(folder.glob("*.txt"))
    
    if len(image_files) == 0:
        raise InputValidationError(
            f"Folder {folder.name} contains 0 image URL files. "
            f"Expected exactly {EXPECTED_IMAGE_FILES_PER_FOLDER} .txt files."
        )
    elif len(image_files) == 1:
        raise InputValidationError(
            f"Folder {folder.name} contains only 1 image URL file. "
            f"Expected exactly {EXPECTED_IMAGE_FILES_PER_FOLDER} .txt files (start and end images)."
        )
    elif len(image_files) > 2:
        raise InputValidationError(
            f"Folder {folder.name} contains {len(image_files)} image URL files. "
            f"Expected exactly {EXPECTED_IMAGE_FILES_PER_FOLDER} .txt files (start and end images)."
        )
    
    # Sort by natsort - first is start, second is end
    sorted_files = natsorted(image_files)
    return sorted_files[0], sorted_files[1]


def discover_input_quartets(prompt_dir: Path, image_url_dir: Path, 
                           num_frames_dir: Path) -> List[InputQuartet]:
    """
    Discover matching quartets: prompt + image_folder + num_frames.
    
    Matching is done by natsort index:
    - First folder matches first prompt.txt and first num_frames.txt
    - Second folder matches second prompt.txt and second num_frames.txt
    - And so on...
    
    Args:
        prompt_dir: Directory containing prompt text files
        image_url_dir: Directory containing image pair folders
        num_frames_dir: Directory containing num frames text files
        
    Returns:
        List of InputQuartet objects
        
    Raises:
        FileNotFoundError: If directories don't exist or empty
        InputValidationError: If counts don't match or folders malformed
    """
    # Discover all folders
    image_folders = discover_image_folders(image_url_dir)
    
    # Get all text files from prompt and num_frames directories
    prompt_files = list(prompt_dir.glob("*.txt"))
    num_frames_files = list(num_frames_dir.glob("*.txt"))
    
    # Check if we have files
    if not prompt_files:
        raise FileNotFoundError(f"No prompt files found in {prompt_dir}")
    if not num_frames_files:
        raise FileNotFoundError(f"No num frames files found in {num_frames_dir}")
    
    # Check if counts match - fail fast
    if len(image_folders) != len(prompt_files) or len(image_folders) != len(num_frames_files):
        raise InputValidationError(
            f"Input count mismatch - cannot proceed. "
            f"Found {len(image_folders)} folders, {len(prompt_files)} prompts, "
            f"{len(num_frames_files)} num_frames. All counts must match exactly."
        )
    
    # Natural sort all lists for consistent ordering
    prompt_files = natsorted(prompt_files)
    num_frames_files = natsorted(num_frames_files)
    
    # Create quartets by matching indices
    quartets = []
    for i, (image_folder, prompt_file, num_frames_file) in enumerate(
        zip(image_folders, prompt_files, num_frames_files)
    ):
        # Validate folder has exactly 2 images
        start_image_file, end_image_file = validate_image_folder(image_folder)
        
        quartet = InputQuartet(
            prompt_file=prompt_file,
            image_folder=image_folder,
            start_image_file=start_image_file,
            end_image_file=end_image_file,
            num_frames_file=num_frames_file
        )
        quartets.append(quartet)
        
        logger.debug(
            f"Quartet {i+1}: folder={image_folder.name}, "
            f"start={start_image_file.name}, end={end_image_file.name}, "
            f"prompt={prompt_file.name}, frames={num_frames_file.name}"
        )
    
    logger.info(f"Found {len(quartets)} input quartets (matched by natsort index)")
    return quartets


def validate_image_url(url: str, file_path: Path) -> None:
    """
    Validate that URL is properly formatted.
    
    Args:
        url: URL string to validate
        file_path: Path to file containing URL (for error messages)
        
    Raises:
        InputValidationError: If URL is invalid
    """
    if not (url.startswith("http://") or url.startswith("https://")):
        raise InputValidationError(f"Invalid URL in {file_path}: {url}")


def load_quartet_data(quartet: InputQuartet) -> Tuple[str, str, str, int]:
    """
    Load all data from quartet files.
    
    Args:
        quartet: InputQuartet with file paths
        
    Returns:
        Tuple of (prompt, start_image_url, end_image_url, num_frames)
        
    Raises:
        InputValidationError: If files are empty or contain invalid data
    """
    try:
        # Load all files
        prompt = quartet.prompt_file.read_text().strip()
        start_image_url = quartet.start_image_file.read_text().strip()
        end_image_url = quartet.end_image_file.read_text().strip()
        num_frames_str = quartet.num_frames_file.read_text().strip()
        
        # Validate non-empty
        if not prompt:
            raise InputValidationError(f"Empty prompt file: {quartet.prompt_file}")
        if not start_image_url:
            raise InputValidationError(f"Empty start image URL file: {quartet.start_image_file}")
        if not end_image_url:
            raise InputValidationError(f"Empty end image URL file: {quartet.end_image_file}")
        if not num_frames_str:
            raise InputValidationError(f"Empty num frames file: {quartet.num_frames_file}")
        
        # Validate URLs
        validate_image_url(start_image_url, quartet.start_image_file)
        validate_image_url(end_image_url, quartet.end_image_file)
        
        # Parse num_frames as integer
        try:
            num_frames = int(num_frames_str)
            if num_frames < 1:
                raise InputValidationError(
                    f"num_frames must be at least 1, got {num_frames} in {quartet.num_frames_file}"
                )
        except ValueError as e:
            raise InputValidationError(
                f"Invalid num_frames in {quartet.num_frames_file}: {num_frames_str}"
            )
        
        logger.debug(
            f"Loaded quartet: prompt='{prompt[:30]}...', "
            f"start='{start_image_url[:40]}...', end='{end_image_url[:40]}...', "
            f"frames={num_frames}"
        )
        
        return prompt, start_image_url, end_image_url, num_frames
        
    except Exception as e:
        logger.error(f"Failed to load quartet files: {e}")
        raise

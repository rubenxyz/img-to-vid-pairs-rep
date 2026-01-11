"""Cleanup utilities for output directories."""
import subprocess
import zipfile
from pathlib import Path
from loguru import logger

def cleanup_output_directory(output_dir: Path) -> None:
    """
    Zips non-mp4 files in the output directory and trashes the originals.
    
    Args:
        output_dir: Path to the directory to clean up
    """
    logger.info("Starting output directory cleanup...")
    
    # 1. Identify files to archive (all non-mp4 files)
    # We list files immediately to avoid picking up the zip file we're about to create
    try:
        all_files = list(output_dir.glob("*"))
    except Exception as e:
        logger.error(f"Failed to list files in {output_dir}: {e}")
        return

    files_to_zip = [
        f for f in all_files 
        if f.is_file() and f.suffix.lower() != '.mp4' and f.name != ".DS_Store"
    ]
    
    if not files_to_zip:
        logger.info("No files to archive found.")
        return

    # 2. Create Zip archive
    zip_path = output_dir / "logs_archive.zip"
    logger.info(f"Archiving {len(files_to_zip)} files to {zip_path.name}")
    
    try:
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for file_path in files_to_zip:
                zipf.write(file_path, arcname=file_path.name)
    except Exception as e:
        logger.error(f"Failed to create archive {zip_path}: {e}")
        return

    # 3. Trash original files
    trashed_count = 0
    trash_cmd_available = True
    
    for file_path in files_to_zip:
        # Skip if somehow the zip file itself is in the list (shouldn't happen due to list order)
        if file_path.resolve() == zip_path.resolve():
            continue
            
        try:
            # Using 'trash' command (requires 'trash' to be installed, e.g. via homebrew)
            subprocess.run(["trash", str(file_path)], check=True, capture_output=True)
            trashed_count += 1
        except FileNotFoundError:
            if trash_cmd_available:
                logger.warning("'trash' command not found in PATH. Skipping trash operation.")
                trash_cmd_available = False
            break
        except subprocess.CalledProcessError as e:
            logger.warning(f"Failed to trash {file_path.name}: {e}")
        except Exception as e:
            logger.warning(f"Error trashing {file_path.name}: {e}")

    if trashed_count > 0:
        logger.success(f"Cleanup complete: Archived and trashed {trashed_count} files.")
    elif not trash_cmd_available:
        logger.info("Files archived but not trashed (trash command missing).")

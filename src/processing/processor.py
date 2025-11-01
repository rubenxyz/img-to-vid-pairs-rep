"""Video generation processor with quartet handling."""
from pathlib import Path
from typing import Dict, Any, Optional, Tuple, List
from datetime import datetime
from loguru import logger
from rich.progress import Progress

from ..api.client import ReplicateClient
from .input_discovery import discover_input_quartets, load_quartet_data
from .profile_loader import load_active_profiles
from .cost_calculator import calculate_video_cost
from .output_generator import save_generation_files
from .duration_handler import process_duration, get_duration_parameter_name, should_include_fps
from ..models.generation import GenerationContext
from ..models.processing import ProcessingContext
from ..models.quartet import InputQuartet
from .generation_logger import log_generation_start, log_generation_complete


def _create_run_directory(output_dir: Path, active_profiles: List[Dict[str, Any]]) -> Path:
    """Create timestamped output directory for this run.
    If exactly one profile is active, use its name as the suffix.
    """
    timestamp = datetime.now().strftime("%y%m%d_%H%M%S")
    if len(active_profiles) == 1:
        # Sanitize profile name for filesystem
        profile_suffix = str(active_profiles[0]['name']).strip().replace('/', '-').replace(' ', '_')
        dir_name = f"{timestamp}_{profile_suffix}"
    else:
        dir_name = f"{timestamp}_VIDEO"
    run_dir = output_dir / dir_name
    run_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"Output directory: {run_dir}")
    return run_dir


def _process_all_videos(client: ReplicateClient, quartets: List[InputQuartet],
                       active_profiles: List[Dict[str, Any]], run_dir: Path,
                       progress: Optional[Progress] = None) -> Tuple[int, float, List[Dict[str, Any]]]:
    """Process all video generations for quartets."""
    total = len(quartets) * len(active_profiles)
    success_count = 0
    total_cost = 0.0
    all_adjustments = []
    
    task_id = None
    if progress:
        task_id = progress.add_task("Generating videos", total=total)
    
    for quartet in quartets:
        for profile in active_profiles:
            # Process single video
            video_cost, adjustment_info = _process_single_video(
                client, quartet, profile, run_dir
            )
            
            # Track adjustment if any
            if adjustment_info and adjustment_info.get('reason'):
                adjustment_record = {
                    'folder': quartet.image_folder.name,
                    'profile': profile['name'],
                    **adjustment_info
                }
                all_adjustments.append(adjustment_record)
            
            success_count += 1
            total_cost += video_cost
            
            if progress and task_id is not None:
                progress.advance(task_id)
    
    return success_count, total_cost, all_adjustments


def process_matrix(context: ProcessingContext) -> Dict[str, Any]:
    """
    Process quartet (prompt + image_pair + frames) with single active profile.
    
    Args:
        context: ProcessingContext with all required paths and client
        
    Returns:
        Dictionary with processing results
        
    Raises:
        Exception: On any processing failure (fail-fast)
    """
    # 1. Discover input quartets
    quartets = discover_input_quartets(
        context.prompt_dir, context.image_url_dir, context.num_frames_dir
    )
    logger.info(f"Found {len(quartets)} input quartets")
    
    # 2. Load video profiles (single profile at a time)
    active_profiles = load_active_profiles(context.profiles_dir)
    logger.info(f"Loaded {len(active_profiles)} video profile(s)")
    
    # 3. Create timestamped output directory
    run_dir = _create_run_directory(context.output_dir, active_profiles)
    
    # 4. Process all quartets with active profiles sequentially
    total = len(quartets) * len(active_profiles)
    success_count, total_cost, all_adjustments = _process_all_videos(
        context.client, quartets, active_profiles, run_dir, context.progress
    )
    
    return {
        "total": total,
        "success": success_count,
        "failed": total - success_count,
        "cost": total_cost,
        "output_dir": run_dir,
        "adjustments": all_adjustments
    }


def _process_single_video(client: ReplicateClient, quartet: InputQuartet,
                         profile: Dict[str, Any], run_dir: Path) -> Tuple[float, Dict[str, Any]]:
    """
    Process a single video generation from quartet.
    
    Args:
        client: Replicate API client
        quartet: InputQuartet with all file paths
        profile: Profile configuration
        run_dir: Output directory
        
    Returns:
        Tuple of (cost, adjustment_info)
        
    Raises:
        Exception: On generation failure
    """
    # Load quartet data
    prompt, start_image_url, end_image_url, num_frames = load_quartet_data(quartet)
    
    # Create output directory using folder name
    video_dir = _create_video_directory(run_dir, quartet.image_folder, profile)
    subfolder_name = video_dir.name
    
    logger.info(f"Processing: {subfolder_name}")
    
    try:
        # Prepare parameters with duration handling
        params, adjustment_info = _prepare_generation_params(profile, num_frames)
        
        # Log generation start
        log_generation_start(subfolder_name, profile, prompt, start_image_url, end_image_url, num_frames, params)
        
        # Generate and download video
        video_url, video_path = _generate_and_download_video(
            client, profile, start_image_url, end_image_url, prompt, 
            params, video_dir, quartet.image_folder.name
        )
        
        # Calculate cost based on actual video duration
        param_name = profile['duration_config']['duration_param_name']
        video_duration = params.get(param_name, num_frames)
        
        # Convert to seconds if needed
        if profile['duration_config']['duration_type'] == 'frames':
            fps = profile['duration_config']['fps']
            video_duration_seconds = int(video_duration / fps)
        else:  # already in seconds
            video_duration_seconds = video_duration
        
        video_cost = calculate_video_cost(profile, video_duration_seconds)
        
        # Create generation context with quartet data
        context = GenerationContext(
            prompt_file=quartet.prompt_file,
            image_url_file=quartet.start_image_file,  # Use start image for compatibility
            num_frames_file=quartet.num_frames_file,
            output_dir=video_dir,
            prompt=prompt,
            image_url=start_image_url,  # Store start image
            num_frames=num_frames,
            profile=profile,
            params=params,
            video_url=video_url,
            video_path=video_path,
            cost=video_cost,
            adjustment_info=adjustment_info
        )
        
        # Save all documentation
        save_generation_files(context, quartet)  # Pass quartet for full file copying
        
        # Log completion
        log_generation_complete(video_path, video_cost)
        
        return video_cost, adjustment_info
        
    except Exception as e:
        logger.error(f"Failed: {quartet.image_folder.name} + {profile['name']}: {e}")
        raise  # Fail-fast philosophy


def _prepare_generation_params(profile: Dict[str, Any], num_frames: int) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Prepare API parameters with duration handling.
    
    Returns:
        Tuple of (params, adjustment_info)
    """
    params = profile['parameters'].copy()
    
    # Process duration based on profile configuration
    adjusted_duration, was_adjusted, adjustment_info = process_duration(num_frames, profile)
    
    # Get the correct parameter name from profile
    param_name = get_duration_parameter_name(profile)
    params[param_name] = adjusted_duration
    
    # Include fps if needed by the model
    if should_include_fps(profile):
        params['fps'] = profile['duration_config']['fps']
    
    return params, adjustment_info


def _create_video_directory(run_dir: Path, image_folder: Path, profile: Dict[str, Any]) -> Path:
    """Create output directory for video generation using folder name."""
    subfolder_name = f"{image_folder.name}_X_{profile['name']}"
    video_dir = run_dir / subfolder_name
    video_dir.mkdir(exist_ok=True)
    return video_dir


# Function removed - functionality moved to split functions in _process_single_video


def _generate_and_download_video(client: ReplicateClient, profile: Dict[str, Any],
                                start_image_url: str, end_image_url: str, prompt: str, 
                                params: Dict[str, Any], video_dir: Path, 
                                folder_name: str) -> Tuple[str, Path]:
    """Generate video from image pair and download it."""
    from .video_downloader import download_video
    
    # Generate video using Replicate API with image pair
    video_url = client.generate_video(
        model_name=profile['model_id'],
        start_image_url=start_image_url,
        end_image_url=end_image_url,
        prompt=prompt,
        params=params,
        start_image_param=profile['start_image_url_param'],
        end_image_param=profile['end_image_url_param']
    )
    
    if not video_url:
        raise Exception(f"Failed to generate video for folder {folder_name}")
    
    # Download video to output directory - use folder name
    video_path = video_dir / f"{folder_name}.mp4"
    download_video(video_url, video_path)
    
    return video_url, video_path
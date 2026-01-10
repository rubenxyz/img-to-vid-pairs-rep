"""Output generation and documentation for video processing."""
import json
import shutil
from pathlib import Path
from loguru import logger

from ..models.generation import GenerationContext
from ..models.markdown_input import InputMarkdown
from ..output.json_generator import JSONGenerator
from ..output.markdown_generator import MarkdownGenerator
from ..output.log_generator import LogGenerator


def save_generation_files(context: GenerationContext, md_input: InputMarkdown) -> None:
    """
    Save comprehensive documentation for video generation.

    All files are saved flat in the output directory with names based on the video filename.

    Args:
        context: GenerationContext with all required data for output generation
        md_input: InputMarkdown with source markdown file and output naming info
    """
    try:
        # Base name for all files (from timestamp-adjusted markdown filename)
        base_name = md_input.output_base_name

        # 1. Save the JSON payload
        json_generator = JSONGenerator()
        payload = json_generator.create_payload(
            context.profile, context.image_url, context.prompt, context.params,
            context.video_url, context.video_path, context.prompt_file,
            context.image_url_file, context.num_frames_file, context.adjustment_info,
            context.original_prompt
        )

        json_path = context.output_dir / f"{base_name}_payload.json"
        with open(json_path, 'w') as f:
            json.dump(payload, f, indent=2)
        logger.debug(f"Saved JSON payload: {json_path.name}")

        # 2. Create human-readable markdown report
        markdown_generator = MarkdownGenerator()
        markdown_content = markdown_generator.create_report(
            context.profile, context.cost, context.prompt, context.image_url, context.num_frames,
            context.params, context.video_url, context.video_path, context.prompt_file,
            context.image_url_file, context.num_frames_file, context.adjustment_info,
            context.original_prompt
        )

        markdown_path = context.output_dir / f"{base_name}_report.md"
        markdown_path.write_text(markdown_content)
        logger.debug(f"Saved markdown report: {markdown_path.name}")

        # 3. Save verbose log for this specific generation
        log_generator = LogGenerator()
        log_content = log_generator.create_log(
            context.output_dir, context.prompt_file, context.image_url_file, context.num_frames_file,
            context.prompt, context.image_url, context.num_frames, context.profile, context.params,
            context.video_url, context.video_path
        )

        log_path = context.output_dir / f"{base_name}.log"
        log_path.write_text(log_content)
        logger.debug(f"Saved generation log: {log_path.name}")

        # 4. Copy source markdown file for reference
        source_md_path = context.output_dir / f"{base_name}_source.md"
        shutil.copy2(md_input.md_file, source_md_path)
        logger.debug(f"Copied source markdown: {source_md_path.name}")

        logger.info(f"📝 Saved all documentation files with base name: {base_name}")

    except Exception as e:
        logger.warning(f"Failed to save some documentation files: {e}")

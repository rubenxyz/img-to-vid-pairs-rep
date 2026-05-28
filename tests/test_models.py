"""Tests for domain models."""
from pathlib import Path
from src.models.generation import GenerationContext
from src.models.markdown_input import InputMarkdown
from src.models.video_request import VideoGenerationResult
from src.models.processing import ProcessingContext
from src.models.processing_config import ProcessingConfig
from src.models.cost_report_data import CostReportData


class TestGenerationContext:
    """Tests for GenerationContext model."""

    def test_creation(self):
        """Test creating a GenerationContext."""
        context = GenerationContext(
            source_file=Path("test_video.md"),
            output_dir=Path("output"),
            prompt="test prompt",
            start_image_url="http://example.com/start.jpg",
            end_image_url="http://example.com/end.jpg",
            num_frames=120,
            profile={"name": "test"},
            params={"resolution": "1080p"},
            video_url="http://example.com/video.mp4",
            video_path=Path("video.mp4"),
            cost=1.0,
        )
        assert context.prompt == "test prompt"
        assert context.num_frames == 120
        assert context.cost == 1.0
        assert context.source_file == Path("test_video.md")

    def test_optional_fields(self):
        """Test optional fields default to None."""
        context = GenerationContext(
            source_file=Path("test.md"),
            output_dir=Path("out"),
            prompt="p",
            start_image_url="http://s.jpg",
            end_image_url="http://e.jpg",
            num_frames=100,
            profile={},
            params={},
            video_url="http://v.mp4",
            video_path=Path("v.mp4"),
            cost=0.0,
        )
        assert context.adjustment_info is None
        assert context.original_prompt is None


class TestInputMarkdown:
    """Tests for InputMarkdown model."""

    def test_creation(self):
        """Test creating an InputMarkdown."""
        md = InputMarkdown(
            md_file=Path("test_video.md"),
            md_stem="test_video",
            prompt="pan slowly to the right",
            num_frames=120,
            start_image_url="http://example.com/start.jpg",
            end_image_url="http://example.com/end.jpg",
            output_base_name="test_video_250110_143000",
        )
        assert md.md_stem == "test_video"
        assert md.num_frames == 120
        assert md.md_filename == "test_video.md"

    def test_md_filename_property(self):
        """Test md_filename returns just the filename."""
        md = InputMarkdown(
            md_file=Path("/some/path/my_video.md"),
            md_stem="my_video",
            prompt="p",
            num_frames=100,
            start_image_url="http://s.jpg",
            end_image_url="http://e.jpg",
            output_base_name="out",
        )
        assert md.md_filename == "my_video.md"

    def test_str_representation(self):
        """Test string representation for logging."""
        md = InputMarkdown(
            md_file=Path("test.md"),
            md_stem="test",
            prompt="a very long prompt that goes on and on",
            num_frames=120,
            start_image_url="http://s.jpg",
            end_image_url="http://e.jpg",
            output_base_name="test_250110_143000",
        )
        result = str(md)
        assert "test.md" in result
        assert "120" in result
        assert "test_250110_143000" in result


class TestVideoGenerationResult:
    """Tests for VideoGenerationResult model."""

    def test_creation(self):
        """Test creating a VideoGenerationResult."""
        result = VideoGenerationResult(
            video_url="http://example.com/video.mp4",
            video_path=Path("output/video.mp4"),
        )
        assert result.video_url == "http://example.com/video.mp4"
        assert result.video_path == Path("output/video.mp4")


class TestProcessingContext:
    """Tests for ProcessingContext model."""

    def test_creation(self):
        """Test creating a ProcessingContext."""
        from unittest.mock import MagicMock
        client = MagicMock()
        ctx = ProcessingContext(
            client=client,
            input_dir=Path("input"),
            profiles_dir=Path("profiles"),
            output_dir=Path("output"),
        )
        assert ctx.input_dir == Path("input")
        assert ctx.output_dir == Path("output")


class TestProcessingConfig:
    """Tests for ProcessingConfig model."""

    def test_creation(self):
        """Test creating a ProcessingConfig."""
        from unittest.mock import MagicMock
        client = MagicMock()
        md = InputMarkdown(
            md_file=Path("test.md"),
            md_stem="test",
            prompt="p",
            num_frames=100,
            start_image_url="http://s.jpg",
            end_image_url="http://e.jpg",
            output_base_name="out",
        )
        config = ProcessingConfig(
            client=client,
            markdown_inputs=[md],
            profile={"name": "test"},
            run_dir=Path("run"),
        )
        assert len(config.markdown_inputs) == 1
        assert config.run_dir == Path("run")


class TestCostReportData:
    """Tests for CostReportData model."""

    def test_creation(self):
        """Test creating a CostReportData."""
        data = CostReportData(
            cost_data=[{"profile": "test", "total_cost": 1.0}],
            duration_list=[{"name": "video1", "duration": 5}],
            profile_totals={"test": 10},
            num_inputs=1,
        )
        assert data.num_inputs == 1
        assert len(data.cost_data) == 1

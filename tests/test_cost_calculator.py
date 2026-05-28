"""Tests for cost calculator."""
import pytest
from src.processing.cost_calculator import calculate_video_cost, _validate_numeric_field


class TestValidateNumericField:
    """Tests for _validate_numeric_field function."""

    def test_valid_integer(self):
        """Test with valid integer value."""
        _validate_numeric_field(10, "test_field", "test_profile")

    def test_valid_float(self):
        """Test with valid float value."""
        _validate_numeric_field(10.5, "test_field", "test_profile")

    def test_zero_value(self):
        """Test with zero value (valid)."""
        _validate_numeric_field(0, "test_field", "test_profile")

    def test_negative_value(self):
        """Test with negative value (invalid)."""
        with pytest.raises(ValueError, match="invalid test_field"):
            _validate_numeric_field(-1, "test_field", "test_profile")

    def test_non_numeric_value(self):
        """Test with non-numeric value (invalid)."""
        with pytest.raises(ValueError, match="invalid test_field"):
            _validate_numeric_field("not_a_number", "test_field", "test_profile")


class TestCalculateVideoCost:
    """Tests for calculate_video_cost function."""

    def test_time_based_pricing(self):
        """Test time-based pricing model (cost_per_second)."""
        profile = {
            "name": "test_profile",
            "pricing": {"cost_per_second": 0.01},
        }
        cost = calculate_video_cost(profile, 300)
        assert cost == 3.0

    def test_zero_cost(self):
        """Test with zero duration."""
        profile = {
            "name": "test_profile",
            "pricing": {"cost_per_second": 0.01},
        }
        cost = calculate_video_cost(profile, 0)
        assert cost == 0.0

    def test_rounding(self):
        """Test cost rounding to 4 decimal places."""
        profile = {
            "name": "test_profile",
            "pricing": {"cost_per_second": 0.0013},
        }
        cost = calculate_video_cost(profile, 100)
        assert cost == 0.13

    def test_missing_pricing_section(self):
        """Test with missing pricing section."""
        profile = {"name": "test_profile"}
        with pytest.raises(ValueError, match="missing pricing configuration"):
            calculate_video_cost(profile, 100)

    def test_missing_cost_per_second(self):
        """Test with missing cost_per_second field."""
        profile = {
            "name": "test_profile",
            "pricing": {"invalid_field": 1.0},
        }
        with pytest.raises(ValueError, match="must have 'cost_per_second'"):
            calculate_video_cost(profile, 100)

    def test_unknown_profile_name(self):
        """Test error message with no profile name."""
        profile = {"pricing": {"cost_per_second": 0.01}}
        with pytest.raises(ValueError, match="Profile 'unknown'"):
            calculate_video_cost({"pricing": {"invalid": 1}}, 100)

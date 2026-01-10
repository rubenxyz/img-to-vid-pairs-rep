"""Cost report formatting utilities."""
from datetime import datetime
from typing import List, Dict, Any


class CostReportFormatter:
    """Formats cost estimation data as markdown."""

    @staticmethod
    def format_report(cost_data: List[Dict[str, Any]], duration_list: List[Dict[str, Any]],
                      num_inputs: int) -> str:
        """
        Format complete cost estimation report as markdown.

        Args:
            cost_data: List of cost calculations per profile
            duration_list: List of video durations (from first profile)
            num_inputs: Number of markdown inputs

        Returns:
            Complete markdown report as string
        """
        sections = []

        # Title and timestamp
        sections.append("# Cost Estimation Report\n")
        sections.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        # Summary section
        sections.append(CostReportFormatter._format_summary(cost_data, num_inputs))

        # Cost by profile section
        sections.append(CostReportFormatter._format_profile_table(cost_data))

        # Duration distribution section
        sections.append(CostReportFormatter._format_duration_table(duration_list))

        # Notes section
        sections.append(CostReportFormatter._format_notes())

        return "\n".join(sections)

    @staticmethod
    def _format_summary(cost_data: List[Dict[str, Any]], num_inputs: int) -> str:
        """Format summary section."""
        if not cost_data:
            return "## Summary\n\nNo cost data available.\n"

        min_cost_per_video = min((c['cost_per_video'] for c in cost_data), default=0)
        max_cost_per_video = max((c['cost_per_video'] for c in cost_data), default=0)
        avg_cost_per_video = sum(c['cost_per_video'] for c in cost_data) / len(cost_data)
        total_profiles = len(cost_data)

        lines = [
            "## Summary\n",
            f"- **Total Videos:** {num_inputs}",
            f"- **Profiles Evaluated:** {total_profiles}",
            f"- **Avg Cost/Video (across profiles):** ${avg_cost_per_video:.4f}",
            f"- **Cost/Video Range:** ${min_cost_per_video:.4f} – ${max_cost_per_video:.4f}\n"
        ]
        return "\n".join(lines)

    @staticmethod
    def _format_profile_table(cost_data: List[Dict[str, Any]]) -> str:
        """Format cost by profile table."""
        lines = [
            "## Cost by Profile\n",
            "| Profile | Model | Cost/Second | Total Duration | Total Cost | Avg Cost/Video |",
            "|---------|-------|-------------|----------------|------------|----------------|"
        ]

        for cost in cost_data:
            row = (
                f"| {cost['profile']} | {cost['model']} | ${cost['cost_per_second']:.4f} | "
                f"{cost['total_seconds']}s | **${cost['total_cost']:.4f}** | "
                f"${cost['cost_per_video']:.4f} |"
            )
            lines.append(row)

        return "\n".join(lines) + "\n"

    @staticmethod
    def _format_duration_table(duration_list: List[Dict[str, Any]]) -> str:
        """Format video duration distribution table."""
        lines = [
            "## Video Duration Distribution (First Profile)\n",
            "| Video | Input Frames | Video Duration |",
            "|-------|--------------|----------------|"
        ]

        for item in duration_list:
            adjusted_marker = " ⚠️" if item.get('adjusted') else ""
            row = f"| {item['name']} | {item['frames']} | {item['duration']}s{adjusted_marker} |"
            lines.append(row)

        # Add total row
        if duration_list:
            total_duration = sum(item['duration'] for item in duration_list)
            lines.append(f"| **TOTAL** | - | **{total_duration}s** |")

        lines.append("\n*⚠️ = Duration adjusted to meet model min/max constraints*\n")
        return "\n".join(lines)

    @staticmethod
    def _format_notes() -> str:
        """Format notes section."""
        lines = [
            "## Notes\n",
            "- All pricing is time-based (cost per second of video output)",
            "- This is an estimate based on configured profiles",
            "- Actual costs may vary if generation fails or retries are needed"
        ]
        return "\n".join(lines)

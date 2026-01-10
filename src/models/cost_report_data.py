"""Cost report data model."""
from dataclasses import dataclass
from typing import List, Dict, Any


@dataclass
class CostReportData:
    """Data for generating cost estimation report."""
    cost_data: List[Dict[str, Any]]
    duration_list: List[Dict[str, Any]]
    profile_totals: Dict[str, int]
    num_inputs: int

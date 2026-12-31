"""File-backed recipe arguments stored together in one CSV."""

from pathlib import Path

import numpy as np

from .._utils._numpy_io import save_arrays_single_csv
from ._utils import iter_csv_calls


def process_arrays_for_single_csv(data: dict, csv_path: Path) -> dict:
    """Save the recipe's arrays in one CSV and update their references."""
    arrays_by_trace = {}
    has_renamed_trace = False

    for ax_key, ax_data in data.get("axes", {}).items():
        arrays_by_trace[ax_key] = {}
        for call, trace_id, original_id in iter_csv_calls(ax_data):
            trace_arrays = {}
            for arg in call.get("args", []):
                var_name = arg.get("name", "data")
                if "_array" in arg:
                    trace_arrays[var_name] = arg.pop("_array")
                    arg["data"] = csv_path.name
                elif isinstance(arg.get("data"), list):
                    trace_arrays[var_name] = np.array(arg["data"])
                    arg["data"] = csv_path.name

            if trace_arrays:
                arrays_by_trace[ax_key][trace_id] = trace_arrays
                has_renamed_trace |= trace_id != original_id

    if any(arrays_by_trace.values()):
        save_arrays_single_csv(arrays_by_trace, csv_path)
        data["data"] = {"csv_path": csv_path.name, "csv_format": "single"}
        if has_renamed_trace:
            data["data"]["unique_trace_ids"] = True

    return data

"""Report generation functions for loudness normalization results.

This module provides functions to generate JSON reports
documenting the processing results for all files.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def generate_report(results: list[dict[str, Any]], output_path: Path) -> None:
    """Generate a JSON report of processing results.

    Args:
        results: List of result dictionaries, one per file.
            Each dictionary should contain:
            - file: Path to the audio file
            - original_lufs: Measured LUFS value (or None)
            - gain_db: Calculated gain in dB (or None)
            - gain_q78: Gain in Q7.8 format (or None)
            - status: "success", "skipped", or "error"
            - error: Error message (if status is "error")
        output_path: Path to write the JSON report.

    Examples:
        >>> from pathlib import Path
        >>> results = [{"file": "track.flac", "status": "success"}]
        >>> generate_report(results, Path("report.json"))
    """
    # Ensure parent directories exist
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Write JSON with formatting
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

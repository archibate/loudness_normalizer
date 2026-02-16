"""Main processing logic for loudness normalization.

This module provides functions to:
- Process single files (measure, calculate gain, tag)
- Process batches of files with progress display
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from tqdm import tqdm

from .gain import calculate_gain, db_to_q78
from .lufs import MeasurementError, measure_flac, measure_mp3
from .tagger import TaggingError, has_loudness_tag, tag_flac, tag_mp3


def process_file(
    filepath: Path,
    target_lufs: float,
    force: bool,
) -> dict[str, Any]:
    """Process a single audio file for loudness normalization.

    Args:
        filepath: Path to the audio file.
        target_lufs: Target LUFS value.
        force: Force re-tagging even if tags exist.

    Returns:
        Dictionary with processing result:
        - file: Path to the file
        - status: "success", "skipped", or "error"
        - original_lufs: Measured LUFS (if processed)
        - gain_db: Calculated gain in dB (if processed)
        - gain_q78: Gain in Q7.8 format (if FLAC)
        - peak: Peak value (if MP3)
        - target_lufs: Target LUFS used
        - error: Error message (if status is "error")
    """
    filepath = Path(filepath)
    result: dict[str, Any] = {
        "file": str(filepath),
        "target_lufs": target_lufs,
    }

    # Check if file exists
    if not filepath.exists():
        result["status"] = "error"
        result["error"] = "File not found"
        return result

    # Check if format is supported
    suffix = filepath.suffix.lower()
    if suffix not in (".flac", ".mp3"):
        result["status"] = "skipped"
        result["error"] = "Unsupported format"
        return result

    # Check for existing tags (unless force is True)
    if not force:
        try:
            if has_loudness_tag(filepath):
                result["status"] = "skipped"
                result["reason"] = "Already tagged"
                return result
        except Exception as e:
            result["status"] = "error"
            result["error"] = str(e)
            return result

    # Measure LUFS
    try:
        if suffix == ".flac":
            measured_lufs = measure_flac(filepath)
        else:  # mp3
            measured_lufs = measure_mp3(filepath)
    except MeasurementError as e:
        result["status"] = "error"
        result["error"] = str(e)
        return result
    except Exception as e:
        result["status"] = "error"
        result["error"] = f"Measurement failed: {e}"
        return result

    result["original_lufs"] = measured_lufs

    # Calculate gain
    gain_db = calculate_gain(measured_lufs, target_lufs)
    result["gain_db"] = gain_db

    # Tag the file
    try:
        if suffix == ".flac":
            gain_q78 = db_to_q78(gain_db)
            result["gain_q78"] = gain_q78
            tag_flac(filepath, gain_q78)
        else:  # mp3
            # For MP3, we don't have true peak measurement
            # Use a default peak value (would need more sophisticated analysis)
            peak = 1.0  # Default to 1.0 (0 dBFS)
            result["peak"] = peak
            tag_mp3(filepath, gain_db, peak)
    except TaggingError as e:
        result["status"] = "error"
        result["error"] = str(e)
        return result
    except Exception as e:
        result["status"] = "error"
        result["error"] = f"Tagging failed: {e}"
        return result

    result["status"] = "success"
    return result


def process_batch(
    filepaths: list[Path],
    target_lufs: float,
    force: bool,
    verbose: bool,
) -> list[dict[str, Any]]:
    """Process multiple audio files for loudness normalization.

    Args:
        filepaths: List of paths to audio files.
        target_lufs: Target LUFS value.
        force: Force re-tagging even if tags exist.
        verbose: Show detailed per-file output.

    Returns:
        List of result dictionaries, one per file.
    """
    results: list[dict[str, Any]] = []

    if not filepaths:
        return results

    # Process files with progress bar
    for filepath in tqdm(filepaths, desc="Processing", disable=verbose):
        result = process_file(filepath, target_lufs, force)
        results.append(result)

        # Verbose output
        if verbose:
            _print_verbose_result(result)

    return results


def _print_verbose_result(result: dict[str, Any]) -> None:
    """Print verbose result for a single file."""
    filepath = result["file"]
    status = result["status"]

    if status == "success":
        original_lufs = result.get("original_lufs", "?")
        gain_db = result.get("gain_db", "?")
        print(f"[OK] {filepath}")
        print(f"    LUFS: {original_lufs:.2f} -> Target: {result['target_lufs']}")
        print(f"    Gain: {gain_db:.2f} dB")
    elif status == "skipped":
        reason = result.get("reason", result.get("error", "Unknown"))
        print(f"[SKIP] {filepath} ({reason})")
    else:  # error
        error = result.get("error", "Unknown error")
        print(f"[ERROR] {filepath}: {error}", file=sys.stderr)

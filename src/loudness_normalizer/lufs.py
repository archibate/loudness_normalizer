"""LUFS measurement functions for audio files.

This module provides functions to measure LUFS (Loudness Units Full Scale)
for FLAC and MP3 audio files using:
- pyloudnorm + soundfile for FLAC files
- FFmpeg ebur128 filter for MP3 files
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pyloudnorm as pyln
import soundfile as sf


class MeasurementError(Exception):
    """Raised when LUFS measurement fails."""

    pass


def measure_flac(filepath: Path) -> float:
    """Measure LUFS for a FLAC file using pyloudnorm.

    Args:
        filepath: Path to the FLAC file.

    Returns:
        The measured LUFS value as a float.

    Raises:
        FileNotFoundError: If the file does not exist.
        MeasurementError: If the measurement fails.

    Examples:
        >>> from pathlib import Path
        >>> lufs = measure_flac(Path("audio.flac"))
        >>> isinstance(lufs, float)
        True
    """
    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    try:
        # Load audio file
        data, sample_rate = sf.read(str(filepath))

        # Handle mono audio by reshaping to 2D
        if data.ndim == 1:
            data = data.reshape(-1, 1)

        # Create BS.1770 meter
        meter = pyln.Meter(sample_rate)

        # Measure integrated loudness
        loudness = meter.integrated_loudness(data)

        if loudness == float("-inf"):
            raise MeasurementError(
                f"Could not measure LUFS for {filepath}: silent or invalid audio"
            )

        return float(loudness)

    except Exception as e:
        if isinstance(e, (FileNotFoundError, MeasurementError)):
            raise
        raise MeasurementError(f"Failed to measure LUFS for {filepath}: {e}") from e


def measure_mp3(filepath: Path) -> float:
    """Measure LUFS for an MP3 file using FFmpeg ebur128 filter.

    Args:
        filepath: Path to the MP3 file.

    Returns:
        The measured LUFS value as a float.

    Raises:
        FileNotFoundError: If the file does not exist.
        MeasurementError: If the measurement fails.

    Examples:
        >>> from pathlib import Path
        >>> lufs = measure_mp3(Path("audio.mp3"))
        >>> isinstance(lufs, float)
        True
    """
    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    try:
        # Run FFmpeg with ebur128 filter to measure loudness
        result = subprocess.run(
            [
                "ffmpeg",
                "-i",
                str(filepath),
                "-filter_complex",
                "ebur128",
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            text=True,
        )

        # FFmpeg outputs loudness info to stderr
        output = result.stderr

        # Parse the integrated loudness value from the summary section
        # Look for the summary section: "Integrated loudness:\n    I:          -6.7 LUFS"
        match = re.search(
            r"Integrated loudness:\s*\n\s*I:\s+(-?\d+\.?\d*)\s+LUFS", output
        )

        if not match:
            raise MeasurementError(
                f"Could not parse LUFS from FFmpeg output for {filepath}"
            )

        lufs = float(match.group(1))

        return lufs

    except Exception as e:
        if isinstance(e, (FileNotFoundError, MeasurementError)):
            raise
        raise MeasurementError(f"Failed to measure LUFS for {filepath}: {e}") from e

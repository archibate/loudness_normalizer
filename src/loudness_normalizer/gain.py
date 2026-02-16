"""Gain calculation and conversion functions for loudness normalization.

This module provides functions to:
- Convert between dB and Q7.8 fixed-point format
- Calculate gain values based on LUFS measurements

Q7.8 Format:
- Q7.8 is a fixed-point format with 7 integer bits and 8 fractional bits
- The unit is 1/256 LU (256 = 1 dB)
- Formula: q78_value = round(db_value * 256)
"""

from __future__ import annotations


def db_to_q78(db: float) -> int:
    """Convert dB value to Q7.8 fixed-point format.

    Args:
        db: The dB value to convert.

    Returns:
        The Q7.8 fixed-point integer representation.

    Examples:
        >>> db_to_q78(0.0)
        0
        >>> db_to_q78(-6.0)
        -1536
        >>> db_to_q78(6.0)
        1536
    """
    return round(db * 256)


def q78_to_db(q78: int) -> float:
    """Convert Q7.8 fixed-point format to dB value.

    Args:
        q78: The Q7.8 fixed-point integer value.

    Returns:
        The dB value.

    Examples:
        >>> q78_to_db(0)
        0.0
        >>> q78_to_db(-1536)
        -6.0
        >>> q78_to_db(1536)
        6.0
    """
    return q78 / 256.0


def calculate_gain(measured_lufs: float, target_lufs: float) -> float:
    """Calculate the gain needed to achieve target loudness.

    The gain is the difference between target and measured LUFS.
    A positive gain means the file needs to be amplified.
    A negative gain means the file needs to be attenuated.

    Args:
        measured_lufs: The measured LUFS value of the audio.
        target_lufs: The target LUFS value.

    Returns:
        The gain in dB needed to achieve the target loudness.

    Examples:
        >>> calculate_gain(-14.0, -20.0)
        -6.0
        >>> calculate_gain(-20.0, -20.0)
        0.0
        >>> calculate_gain(-8.0, -20.0)
        -12.0
    """
    return target_lufs - measured_lufs

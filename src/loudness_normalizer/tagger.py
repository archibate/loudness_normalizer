"""Metadata tagging functions for FLAC and MP3 files.

This module provides functions to:
- Tag FLAC files with R128_TRACK_GAIN (Q7.8 format)
- Tag MP3 files with REPLAYGAIN_TRACK_GAIN and REPLAYGAIN_TRACK_PEAK
- Check for existing loudness tags
"""

from __future__ import annotations

from pathlib import Path

from mutagen.flac import FLAC
from mutagen.id3 import TXXX
from mutagen.mp3 import MP3


class TaggingError(Exception):
    """Raised when metadata tagging fails."""

    pass


def tag_flac(filepath: Path, gain_q78: int) -> None:
    """Add R128_TRACK_GAIN tag to a FLAC file.

    Args:
        filepath: Path to the FLAC file.
        gain_q78: Gain value in Q7.8 fixed-point format.

    Raises:
        FileNotFoundError: If the file does not exist.
        TaggingError: If the tagging fails.

    Examples:
        >>> from pathlib import Path
        >>> tag_flac(Path("audio.flac"), -1536)  # -6 dB
    """
    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    try:
        audio = FLAC(str(filepath))

        # Ensure tags exist
        if audio.tags is None:
            audio.add_tags()

        # Add/update R128_TRACK_GAIN tag
        audio.tags["R128_TRACK_GAIN"] = str(gain_q78)
        audio.save()

    except Exception as e:
        if isinstance(e, FileNotFoundError):
            raise
        raise TaggingError(f"Failed to tag FLAC file {filepath}: {e}") from e


def tag_mp3(filepath: Path, gain_db: float, peak: float) -> None:
    """Add ReplayGain tags to an MP3 file.

    Adds REPLAYGAIN_TRACK_GAIN and REPLAYGAIN_TRACK_PEAK tags
    as ID3v2 TXXX frames.

    Args:
        filepath: Path to the MP3 file.
        gain_db: Gain value in dB.
        peak: Peak amplitude (0-1 range).

    Raises:
        FileNotFoundError: If the file does not exist.
        TaggingError: If the tagging fails.

    Examples:
        >>> from pathlib import Path
        >>> tag_mp3(Path("audio.mp3"), -6.0, 0.9)
    """
    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    try:
        audio = MP3(str(filepath))

        # Ensure ID3 tags exist
        if audio.tags is None:
            audio.add_tags()

        # Format gain value with sign
        if gain_db >= 0:
            gain_str = f"+{gain_db:.2f} dB"
        else:
            gain_str = f"{gain_db:.2f} dB"

        # Format peak value with 6 decimal places
        peak_str = f"{peak:.6f}"

        # Remove existing ReplayGain tags if present
        frames_to_remove = []
        for frame_id, frame in audio.tags.items():
            if isinstance(frame, TXXX):
                if frame.desc in ("REPLAYGAIN_TRACK_GAIN", "REPLAYGAIN_TRACK_PEAK"):
                    frames_to_remove.append(frame_id)

        for frame_id in frames_to_remove:
            del audio.tags[frame_id]

        # Add ReplayGain tags
        audio.tags.add(
            TXXX(
                encoding=3,  # UTF-8
                desc="REPLAYGAIN_TRACK_GAIN",
                text=gain_str,
            )
        )
        audio.tags.add(
            TXXX(
                encoding=3,  # UTF-8
                desc="REPLAYGAIN_TRACK_PEAK",
                text=peak_str,
            )
        )

        audio.save()

    except Exception as e:
        if isinstance(e, FileNotFoundError):
            raise
        raise TaggingError(f"Failed to tag MP3 file {filepath}: {e}") from e


def has_loudness_tag(filepath: Path) -> bool:
    """Check if a file has existing loudness normalization tags.

    For FLAC files, checks for R128_TRACK_GAIN tag.
    For MP3 files, checks for REPLAYGAIN_TRACK_GAIN tag.

    Args:
        filepath: Path to the audio file.

    Returns:
        True if the file has loudness tags, False otherwise.

    Raises:
        FileNotFoundError: If the file does not exist.

    Examples:
        >>> from pathlib import Path
        >>> has_loudness_tag(Path("tagged.flac"))
        True
        >>> has_loudness_tag(Path("untagged.flac"))
        False
    """
    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    suffix = filepath.suffix.lower()

    try:
        if suffix == ".flac":
            audio = FLAC(str(filepath))
            return audio.tags is not None and "R128_TRACK_GAIN" in audio.tags

        elif suffix == ".mp3":
            audio = MP3(str(filepath))
            if audio.tags is None:
                return False

            for frame in audio.tags.values():
                if isinstance(frame, TXXX):
                    if frame.desc == "REPLAYGAIN_TRACK_GAIN":
                        return True

            return False

        else:
            # Unsupported format
            return False

    except Exception:
        # If we can't read the file, it doesn't have valid tags
        return False

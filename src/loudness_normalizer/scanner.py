"""File scanning functions for finding FLAC and MP3 files.

This module provides functions to:
- Scan directories recursively for audio files
- Filter by supported file extensions (FLAC, MP3)
- Handle single files and directories
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable


# Supported audio file extensions (case-insensitive)
SUPPORTED_EXTENSIONS = {".flac", ".mp3"}


def scan_files(paths: list[Path]) -> list[Path]:
    """Scan paths for FLAC and MP3 files.

    Handles both single files and directories. For directories,
    scans recursively for all supported audio files.

    Args:
        paths: List of paths to files or directories.

    Returns:
        Sorted list of unique audio file paths found.

    Examples:
        >>> from pathlib import Path
        >>> files = scan_files([Path("/music/album1"), Path("/music/track.mp3")])
        >>> len(files) > 0
        True
    """
    found_files: set[Path] = set()

    for path in paths:
        if not path.exists():
            # Skip nonexistent paths silently
            continue

        if path.is_file():
            # Single file - check if supported
            if _is_supported_file(path):
                found_files.add(path.resolve())

        elif path.is_dir():
            # Directory - scan recursively
            for file_path in _scan_directory(path):
                found_files.add(file_path.resolve())

    # Return sorted list
    return sorted(found_files)


def _scan_directory(directory: Path) -> Iterable[Path]:
    """Recursively scan a directory for supported audio files.

    Args:
        directory: Path to directory to scan.

    Yields:
        Paths to supported audio files.
    """
    try:
        for entry in directory.iterdir():
            if entry.is_file() and _is_supported_file(entry):
                yield entry
            elif entry.is_dir():
                # Follow symlinks to directories
                try:
                    yield from _scan_directory(entry)
                except (PermissionError, OSError):
                    # Skip directories we can't access
                    pass
    except (PermissionError, OSError):
        # Skip directories we can't access
        pass


def _is_supported_file(filepath: Path) -> bool:
    """Check if a file has a supported audio extension.

    Args:
        filepath: Path to the file.

    Returns:
        True if the file has a supported extension.
    """
    return filepath.suffix.lower() in SUPPORTED_EXTENSIONS

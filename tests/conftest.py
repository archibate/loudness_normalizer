"""Pytest fixtures for loudness-normalizer tests."""

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Generator

import numpy as np
import pytest
import soundfile as sf


@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_rate() -> int:
    """Standard sample rate for test audio."""
    return 44100


@pytest.fixture
def duration() -> float:
    """Duration in seconds for test audio."""
    return 1.0


def generate_sine_wave(
    frequency: float,
    sample_rate: int,
    duration: float,
    amplitude: float = 1.0,
    stereo: bool = True,
) -> np.ndarray:
    """Generate a sine wave audio signal."""
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    wave = amplitude * np.sin(2 * np.pi * frequency * t)
    if stereo:
        wave = np.column_stack([wave, wave])
    return wave


@pytest.fixture
def flac_file_factory(temp_dir: Path, sample_rate: int, duration: float):
    """Factory fixture to create FLAC files with specific loudness."""

    def _factory(name: str, lufs_target: float = -14.0, stereo: bool = True) -> Path:
        """Create a FLAC file with approximate target LUFS.

        Args:
            name: File name (without extension)
            lufs_target: Target LUFS value (approximate)
            stereo: Whether to create stereo audio

        Returns:
            Path to the created FLAC file
        """
        filepath = temp_dir / f"{name}.flac"

        # Generate sine wave
        # Approximate amplitude to achieve target LUFS
        # LUFS is roughly 10 * log10(rms), so we adjust amplitude
        # This is approximate; actual LUFS will be measured
        amplitude = 10 ** (lufs_target / 20) * 2  # Rough scaling
        amplitude = min(amplitude, 1.0)  # Clamp to avoid clipping

        audio = generate_sine_wave(440.0, sample_rate, duration, amplitude, stereo)

        sf.write(str(filepath), audio, sample_rate, format="FLAC")
        return filepath

    return _factory


@pytest.fixture
def mp3_file_factory(temp_dir: Path, sample_rate: int, duration: float):
    """Factory fixture to create MP3 files with specific loudness."""

    def _factory(name: str, lufs_target: float = -14.0, stereo: bool = True) -> Path:
        """Create an MP3 file with approximate target LUFS.

        Args:
            name: File name (without extension)
            lufs_target: Target LUFS value (approximate)
            stereo: Whether to create stereo audio

        Returns:
            Path to the created MP3 file
        """
        # First create a WAV file
        wav_path = temp_dir / f"{name}.wav"
        mp3_path = temp_dir / f"{name}.mp3"

        amplitude = 10 ** (lufs_target / 20) * 2
        amplitude = min(amplitude, 1.0)

        audio = generate_sine_wave(440.0, sample_rate, duration, amplitude, stereo)

        sf.write(str(wav_path), audio, sample_rate, format="WAV")

        # Convert to MP3 using FFmpeg
        result = subprocess.run(
            ["ffmpeg", "-y", "-i", str(wav_path), "-q:a", "2", str(mp3_path)],
            capture_output=True,
            text=True,
        )

        # Clean up WAV file
        wav_path.unlink(missing_ok=True)

        if result.returncode != 0:
            pytest.skip(f"FFmpeg not available or failed: {result.stderr}")

        return mp3_path

    return _factory


@pytest.fixture
def flac_file(flac_file_factory) -> Path:
    """Create a standard test FLAC file."""
    return flac_file_factory("test_audio", lufs_target=-14.0)


@pytest.fixture
def mp3_file(mp3_file_factory) -> Path:
    """Create a standard test MP3 file."""
    return mp3_file_factory("test_audio", lufs_target=-14.0)


@pytest.fixture
def corrupted_file(temp_dir: Path) -> Path:
    """Create a corrupted audio file for error handling tests."""
    filepath = temp_dir / "corrupted.flac"
    filepath.write_text("This is not a valid FLAC file")
    return filepath


@pytest.fixture
def tagged_flac_file(flac_file_factory) -> Path:
    """Create a FLAC file with existing R128 tag."""
    from mutagen.flac import FLAC

    filepath = flac_file_factory("tagged_audio")
    audio = FLAC(str(filepath))
    audio.tags["R128_TRACK_GAIN"] = "-1536"  # -6 dB
    audio.save()
    return filepath


@pytest.fixture
def tagged_mp3_file(mp3_file_factory) -> Path:
    """Create an MP3 file with existing ReplayGain tags."""
    from mutagen.mp3 import MP3
    from mutagen.id3 import TXXX

    filepath = mp3_file_factory("tagged_audio")
    audio = MP3(str(filepath))
    audio.tags.add(TXXX(desc="REPLAYGAIN_TRACK_GAIN", text="-6.00 dB"))
    audio.tags.add(TXXX(desc="REPLAYGAIN_TRACK_PEAK", text="0.9"))
    audio.save()
    return filepath


def pytest_configure(config):
    """Check for FFmpeg availability."""
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            pytest.mark.skip("FFmpeg not available")
    except FileNotFoundError:
        pytest.mark.skip("FFmpeg not available")

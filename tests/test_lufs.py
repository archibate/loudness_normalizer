"""Tests for LUFS measurement functions."""

import subprocess
from pathlib import Path

import pytest

from loudness_normalizer.lufs import measure_flac, measure_mp3


class TestMeasureFlac:
    """Tests for measure_flac function."""

    def test_measure_flac_basic(self, flac_file: Path) -> None:
        """Should measure LUFS for a FLAC file and return a float."""
        lufs = measure_flac(flac_file)

        assert isinstance(lufs, float)
        # LUFS values are typically in the range -30 to 0 for normal audio
        assert -50.0 < lufs < 0.0

    def test_measure_flac_quiet_file(self, flac_file_factory) -> None:
        """Should correctly measure LUFS for a quiet file (lower amplitude)."""
        quiet_file = flac_file_factory("quiet", lufs_target=-24.0)
        lufs = measure_flac(quiet_file)

        # Should be quieter than the standard test file
        # Use wide tolerance since amplitude-to-LUFS is approximate
        assert -30.0 < lufs < -10.0

    def test_measure_flac_loud_file(self, flac_file_factory) -> None:
        """Should correctly measure LUFS for a loud file (higher amplitude)."""
        loud_file = flac_file_factory("loud", lufs_target=-8.0)
        lufs = measure_flac(loud_file)

        # Should be louder than the standard test file
        # Use wide tolerance since amplitude-to-LUFS is approximate
        assert -10.0 < lufs < 0.0

    def test_measure_flac_stereo(self, flac_file_factory) -> None:
        """Should correctly measure stereo FLAC files."""
        stereo_file = flac_file_factory("stereo", lufs_target=-14.0, stereo=True)
        lufs = measure_flac(stereo_file)

        assert isinstance(lufs, float)
        assert -50.0 < lufs < 0.0

    def test_measure_flac_mono(self, temp_dir, sample_rate, duration) -> None:
        """Should correctly measure mono FLAC files."""
        import numpy as np
        import soundfile as sf

        # Create mono FLAC file
        mono_file = temp_dir / "mono.flac"
        t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
        wave = 0.5 * np.sin(2 * np.pi * 440 * t)
        sf.write(str(mono_file), wave, sample_rate, format="FLAC")

        lufs = measure_flac(mono_file)

        assert isinstance(lufs, float)
        assert -50.0 < lufs < 0.0

    def test_measure_flac_corrupted_file(self, corrupted_file: Path) -> None:
        """Should raise an error for corrupted files."""
        with pytest.raises(Exception):
            measure_flac(corrupted_file)

    def test_measure_flac_nonexistent_file(self, temp_dir: Path) -> None:
        """Should raise FileNotFoundError for nonexistent files."""
        nonexistent = temp_dir / "nonexistent.flac"
        with pytest.raises(FileNotFoundError):
            measure_flac(nonexistent)


class TestMeasureMp3:
    """Tests for measure_mp3 function."""

    @pytest.fixture(autouse=True)
    def check_ffmpeg(self) -> None:
        """Skip tests if FFmpeg is not available."""
        try:
            result = subprocess.run(
                ["ffmpeg", "-version"],
                capture_output=True,
                text=True,
            )
            if result.returncode != 0:
                pytest.skip("FFmpeg not available")
        except FileNotFoundError:
            pytest.skip("FFmpeg not available")

    def test_measure_mp3_basic(self, mp3_file: Path) -> None:
        """Should measure LUFS for an MP3 file and return a float."""
        lufs = measure_mp3(mp3_file)

        assert isinstance(lufs, float)
        # LUFS values are typically in the range -30 to 0 for normal audio
        assert -50.0 < lufs < 0.0

    def test_measure_mp3_quiet_file(self, mp3_file_factory) -> None:
        """Should correctly measure LUFS for a quiet MP3 file (lower amplitude)."""
        quiet_file = mp3_file_factory("quiet", lufs_target=-24.0)
        lufs = measure_mp3(quiet_file)

        # Should be quieter than the standard test file
        # Use wide tolerance since amplitude-to-LUFS is approximate
        assert -30.0 < lufs < -5.0

    def test_measure_mp3_loud_file(self, mp3_file_factory) -> None:
        """Should correctly measure LUFS for a loud MP3 file (higher amplitude)."""
        loud_file = mp3_file_factory("loud", lufs_target=-8.0)
        lufs = measure_mp3(loud_file)

        # Should be louder than the standard test file
        # Use wide tolerance since amplitude-to-LUFS is approximate
        assert -15.0 < lufs < 0.0

    def test_measure_mp3_stereo(self, mp3_file_factory) -> None:
        """Should correctly measure stereo MP3 files."""
        stereo_file = mp3_file_factory("stereo", lufs_target=-14.0, stereo=True)
        lufs = measure_mp3(stereo_file)

        assert isinstance(lufs, float)
        assert -50.0 < lufs < 0.0

    def test_measure_mp3_corrupted_file(self, temp_dir: Path) -> None:
        """Should raise an error for corrupted MP3 files."""
        corrupted_mp3 = temp_dir / "corrupted.mp3"
        corrupted_mp3.write_text("This is not a valid MP3 file")

        with pytest.raises(Exception):
            measure_mp3(corrupted_mp3)

    def test_measure_mp3_nonexistent_file(self, temp_dir: Path) -> None:
        """Should raise FileNotFoundError for nonexistent files."""
        nonexistent = temp_dir / "nonexistent.mp3"
        with pytest.raises(FileNotFoundError):
            measure_mp3(nonexistent)


class TestLufsConsistency:
    """Tests for consistency between FLAC and MP3 measurement."""

    @pytest.fixture(autouse=True)
    def check_ffmpeg(self) -> None:
        """Skip tests if FFmpeg is not available."""
        try:
            result = subprocess.run(
                ["ffmpeg", "-version"],
                capture_output=True,
                text=True,
            )
            if result.returncode != 0:
                pytest.skip("FFmpeg not available")
        except FileNotFoundError:
            pytest.skip("FFmpeg not available")

    def test_flac_and_mp3_similar_content(
        self, flac_file: Path, mp3_file: Path
    ) -> None:
        """FLAC and MP3 with similar content should have similar LUFS.

        Note: MP3 encoding can slightly affect loudness, so we use
        a wider tolerance.
        """
        flac_lufs = measure_flac(flac_file)
        mp3_lufs = measure_mp3(mp3_file)

        # MP3 encoding can affect loudness by a few dB
        # We use a tolerance of 5 dB due to MP3 encoding effects
        assert abs(flac_lufs - mp3_lufs) < 5.0

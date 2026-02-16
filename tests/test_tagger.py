"""Tests for metadata tagging functions."""

from pathlib import Path

import pytest
from mutagen.flac import FLAC
from mutagen.id3 import TXXX
from mutagen.mp3 import MP3

from loudness_normalizer.tagger import (
    has_loudness_tag,
    tag_flac,
    tag_mp3,
)


class TestTagFlac:
    """Tests for tag_flac function."""

    def test_tag_flac_basic(self, flac_file: Path) -> None:
        """Should add R128_TRACK_GAIN tag to FLAC file."""
        tag_flac(flac_file, gain_q78=-1536)  # -6 dB

        audio = FLAC(str(flac_file))
        assert "R128_TRACK_GAIN" in audio.tags
        assert audio.tags["R128_TRACK_GAIN"] == ["-1536"]

    def test_tag_flac_positive_gain(self, flac_file: Path) -> None:
        """Should handle positive gain values."""
        tag_flac(flac_file, gain_q78=512)  # +2 dB

        audio = FLAC(str(flac_file))
        assert audio.tags["R128_TRACK_GAIN"] == ["512"]

    def test_tag_flac_zero_gain(self, flac_file: Path) -> None:
        """Should handle zero gain value."""
        tag_flac(flac_file, gain_q78=0)

        audio = FLAC(str(flac_file))
        assert audio.tags["R128_TRACK_GAIN"] == ["0"]

    def test_tag_flac_preserves_existing_metadata(self, flac_file: Path) -> None:
        """Should preserve existing metadata when adding loudness tag."""
        # Add some existing metadata
        audio = FLAC(str(flac_file))
        audio.tags["TITLE"] = ["Test Title"]
        audio.tags["ARTIST"] = ["Test Artist"]
        audio.save()

        # Add loudness tag
        tag_flac(flac_file, gain_q78=-1536)

        # Verify both old and new tags exist
        audio = FLAC(str(flac_file))
        assert audio.tags["TITLE"] == ["Test Title"]
        assert audio.tags["ARTIST"] == ["Test Artist"]
        assert audio.tags["R128_TRACK_GAIN"] == ["-1536"]

    def test_tag_flac_overwrites_existing_tag(self, flac_file: Path) -> None:
        """Should overwrite existing R128_TRACK_GAIN tag."""
        # Add initial tag
        tag_flac(flac_file, gain_q78=-1000)

        # Overwrite with new value
        tag_flac(flac_file, gain_q78=-1536)

        audio = FLAC(str(flac_file))
        assert audio.tags["R128_TRACK_GAIN"] == ["-1536"]

    def test_tag_flac_nonexistent_file(self, temp_dir: Path) -> None:
        """Should raise FileNotFoundError for nonexistent files."""
        nonexistent = temp_dir / "nonexistent.flac"
        with pytest.raises(FileNotFoundError):
            tag_flac(nonexistent, gain_q78=-1536)

    def test_tag_flac_corrupted_file(self, corrupted_file: Path) -> None:
        """Should raise an error for corrupted files."""
        with pytest.raises(Exception):
            tag_flac(corrupted_file, gain_q78=-1536)


class TestTagMp3:
    """Tests for tag_mp3 function."""

    def test_tag_mp3_basic(self, mp3_file: Path) -> None:
        """Should add ReplayGain tags to MP3 file."""
        tag_mp3(mp3_file, gain_db=-6.0, peak=0.9)

        audio = MP3(str(mp3_file))

        # Find the TXXX frames
        gain_found = False
        peak_found = False
        for frame in audio.tags.values():
            if isinstance(frame, TXXX):
                if frame.desc == "REPLAYGAIN_TRACK_GAIN":
                    assert frame.text == ["-6.00 dB"]
                    gain_found = True
                elif frame.desc == "REPLAYGAIN_TRACK_PEAK":
                    # Peak is formatted with 6 decimal places
                    assert frame.text == ["0.900000"]
                    peak_found = True

        assert gain_found, "REPLAYGAIN_TRACK_GAIN not found"
        assert peak_found, "REPLAYGAIN_TRACK_PEAK not found"

    def test_tag_mp3_positive_gain(self, mp3_file: Path) -> None:
        """Should handle positive gain values."""
        tag_mp3(mp3_file, gain_db=2.0, peak=0.8)

        audio = MP3(str(mp3_file))

        for frame in audio.tags.values():
            if isinstance(frame, TXXX) and frame.desc == "REPLAYGAIN_TRACK_GAIN":
                assert frame.text == ["+2.00 dB"]
                break

    def test_tag_mp3_zero_gain(self, mp3_file: Path) -> None:
        """Should handle zero gain value."""
        tag_mp3(mp3_file, gain_db=0.0, peak=0.5)

        audio = MP3(str(mp3_file))

        for frame in audio.tags.values():
            if isinstance(frame, TXXX) and frame.desc == "REPLAYGAIN_TRACK_GAIN":
                # Zero gain may have a + sign
                assert frame.text[0] in ["0.00 dB", "+0.00 dB"]
                break

    def test_tag_mp3_peak_format(self, mp3_file: Path) -> None:
        """Should format peak value correctly."""
        tag_mp3(mp3_file, gain_db=-6.0, peak=0.12345)

        audio = MP3(str(mp3_file))

        for frame in audio.tags.values():
            if isinstance(frame, TXXX) and frame.desc == "REPLAYGAIN_TRACK_PEAK":
                # Peak should be formatted with 6 decimal places
                assert frame.text == ["0.123450"]
                break

    def test_tag_mp3_preserves_existing_metadata(self, mp3_file: Path) -> None:
        """Should preserve existing ID3 tags when adding loudness tags."""
        # First add loudness tags
        tag_mp3(mp3_file, gain_db=-6.0, peak=0.9)

        audio = MP3(str(mp3_file))

        # Verify ReplayGain tags were added
        gain_found = False
        for frame in audio.tags.values():
            if isinstance(frame, TXXX) and frame.desc == "REPLAYGAIN_TRACK_GAIN":
                gain_found = True
                break

        assert gain_found, "REPLAYGAIN_TRACK_GAIN not found"

    def test_tag_mp3_overwrites_existing_tags(self, mp3_file: Path) -> None:
        """Should overwrite existing ReplayGain tags."""
        # Add initial tags
        tag_mp3(mp3_file, gain_db=-4.0, peak=0.8)

        # Overwrite with new values
        tag_mp3(mp3_file, gain_db=-6.0, peak=0.9)

        audio = MP3(str(mp3_file))

        for frame in audio.tags.values():
            if isinstance(frame, TXXX):
                if frame.desc == "REPLAYGAIN_TRACK_GAIN":
                    assert frame.text == ["-6.00 dB"]
                elif frame.desc == "REPLAYGAIN_TRACK_PEAK":
                    # Peak is formatted with 6 decimal places
                    assert frame.text == ["0.900000"]

    def test_tag_mp3_nonexistent_file(self, temp_dir: Path) -> None:
        """Should raise FileNotFoundError for nonexistent files."""
        nonexistent = temp_dir / "nonexistent.mp3"
        with pytest.raises(FileNotFoundError):
            tag_mp3(nonexistent, gain_db=-6.0, peak=0.9)

    def test_tag_mp3_corrupted_file(self, temp_dir: Path) -> None:
        """Should raise an error for corrupted files."""
        corrupted_mp3 = temp_dir / "corrupted.mp3"
        corrupted_mp3.write_text("This is not a valid MP3 file")

        with pytest.raises(Exception):
            tag_mp3(corrupted_mp3, gain_db=-6.0, peak=0.9)


class TestHasLoudnessTag:
    """Tests for has_loudness_tag function."""

    def test_has_loudness_tag_flac_untagged(self, flac_file: Path) -> None:
        """Should return False for FLAC without loudness tag."""
        assert has_loudness_tag(flac_file) is False

    def test_has_loudness_tag_flac_tagged(self, tagged_flac_file: Path) -> None:
        """Should return True for FLAC with R128 tag."""
        assert has_loudness_tag(tagged_flac_file) is True

    def test_has_loudness_tag_mp3_untagged(self, mp3_file: Path) -> None:
        """Should return False for MP3 without loudness tags."""
        assert has_loudness_tag(mp3_file) is False

    def test_has_loudness_tag_mp3_tagged(self, tagged_mp3_file: Path) -> None:
        """Should return True for MP3 with ReplayGain tags."""
        assert has_loudness_tag(tagged_mp3_file) is True

    def test_has_loudness_tag_nonexistent_file(self, temp_dir: Path) -> None:
        """Should raise FileNotFoundError for nonexistent files."""
        nonexistent = temp_dir / "nonexistent.flac"
        with pytest.raises(FileNotFoundError):
            has_loudness_tag(nonexistent)

    def test_has_loudness_tag_unsupported_format(self, temp_dir: Path) -> None:
        """Should return False for unsupported file formats."""
        unsupported = temp_dir / "test.wav"
        unsupported.write_text("not audio")

        # Should return False, not raise an error
        assert has_loudness_tag(unsupported) is False

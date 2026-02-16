"""Tests for gain calculation and conversion functions."""

import pytest

from loudness_normalizer.gain import (
    calculate_gain,
    db_to_q78,
    q78_to_db,
)


class TestDbToQ78:
    """Tests for db_to_q78 function."""

    def test_zero_db(self) -> None:
        """0 dB should convert to 0 in Q7.8 format."""
        assert db_to_q78(0.0) == 0

    def test_positive_db(self) -> None:
        """Positive dB values should convert correctly."""
        # 6 dB = 6 * 256 = 1536
        assert db_to_q78(6.0) == 1536

    def test_negative_db(self) -> None:
        """Negative dB values should convert correctly."""
        # -6 dB = -6 * 256 = -1536
        assert db_to_q78(-6.0) == -1536

    def test_fractional_db(self) -> None:
        """Fractional dB values should round correctly."""
        # 3.5 dB = 3.5 * 256 = 896
        assert db_to_q78(3.5) == 896

    def test_fractional_db_rounding(self) -> None:
        """Values that don't divide evenly should round correctly."""
        # 1.1 dB = 1.1 * 256 = 281.6 -> 282
        assert db_to_q78(1.1) == 282

    def test_large_positive_db(self) -> None:
        """Large positive dB values should work."""
        # 20 dB = 20 * 256 = 5120
        assert db_to_q78(20.0) == 5120

    def test_large_negative_db(self) -> None:
        """Large negative dB values should work."""
        # -20 dB = -20 * 256 = -5120
        assert db_to_q78(-20.0) == -5120


class TestQ78ToDb:
    """Tests for q78_to_db function."""

    def test_zero_q78(self) -> None:
        """0 in Q7.8 format should convert to 0 dB."""
        assert q78_to_db(0) == 0.0

    def test_positive_q78(self) -> None:
        """Positive Q7.8 values should convert correctly."""
        # 1536 / 256 = 6.0 dB
        assert q78_to_db(1536) == 6.0

    def test_negative_q78(self) -> None:
        """Negative Q7.8 values should convert correctly."""
        # -1536 / 256 = -6.0 dB
        assert q78_to_db(-1536) == -6.0

    def test_fractional_q78(self) -> None:
        """Fractional dB values in Q7.8 should convert correctly."""
        # 896 / 256 = 3.5 dB
        assert q78_to_db(896) == 3.5


class TestCalculateGain:
    """Tests for calculate_gain function."""

    def test_calculate_gain_zero(self) -> None:
        """When measured equals target, gain should be zero."""
        assert calculate_gain(-14.0, -14.0) == 0.0

    def test_calculate_gain_positive(self) -> None:
        """File too quiet needs positive gain.

        If file is at -14 LUFS and target is -20 LUFS,
        gain = target - measured = -20 - (-14) = -6 dB
        """
        assert calculate_gain(-14.0, -20.0) == -6.0

    def test_calculate_gain_negative(self) -> None:
        """File too loud needs negative gain.

        If file is at -8 LUFS and target is -20 LUFS,
        gain = target - measured = -20 - (-8) = -12 dB
        """
        assert calculate_gain(-8.0, -20.0) == -12.0

    def test_calculate_gain_default_target(self) -> None:
        """With -20 LUFS target (default), verify calculation."""
        # -12 LUFS measured -> -8 dB gain needed
        assert calculate_gain(-12.0, -20.0) == -8.0

    def test_calculate_gain_custom_target(self) -> None:
        """With -16 LUFS target, verify calculation."""
        # -14 LUFS measured -> -2 dB gain needed
        assert calculate_gain(-14.0, -16.0) == -2.0

    def test_calculate_gain_very_quiet_file(self) -> None:
        """Very quiet file needs large positive gain."""
        # -30 LUFS measured -> 10 dB gain needed for -20 target
        assert calculate_gain(-30.0, -20.0) == 10.0

    def test_calculate_gain_very_loud_file(self) -> None:
        """Very loud file needs large negative gain."""
        # -2 LUFS measured -> -18 dB gain needed for -20 target
        assert calculate_gain(-2.0, -20.0) == -18.0

    def test_roundtrip_conversion(self) -> None:
        """Converting gain to Q7.8 and back should be close to original."""
        measured_lufs = -14.0
        target_lufs = -20.0

        gain_db = calculate_gain(measured_lufs, target_lufs)
        gain_q78 = db_to_q78(gain_db)
        recovered_db = q78_to_db(gain_q78)

        # Should be exact since -6.0 * 256 = -1536 (integer)
        assert recovered_db == gain_db

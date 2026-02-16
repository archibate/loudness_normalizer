"""Tests for report generation functions."""

import json
from pathlib import Path

import pytest

from loudness_normalizer.report import generate_report


class TestGenerateReport:
    """Tests for generate_report function."""

    def test_generate_report_basic(self, temp_dir: Path) -> None:
        """Should generate a JSON report file."""
        report_path = temp_dir / "report.json"

        results = [
            {
                "file": "/music/track1.flac",
                "original_lufs": -14.0,
                "gain_db": -6.0,
                "gain_q78": -1536,
                "status": "success",
            }
        ]

        generate_report(results, report_path)

        assert report_path.exists()

        with open(report_path) as f:
            data = json.load(f)

        assert len(data) == 1
        assert data[0]["file"] == "/music/track1.flac"
        assert data[0]["original_lufs"] == -14.0
        assert data[0]["gain_db"] == -6.0
        assert data[0]["gain_q78"] == -1536
        assert data[0]["status"] == "success"

    def test_generate_report_multiple_files(self, temp_dir: Path) -> None:
        """Should handle multiple file results."""
        report_path = temp_dir / "report.json"

        results = [
            {
                "file": "/music/track1.flac",
                "original_lufs": -14.0,
                "gain_db": -6.0,
                "gain_q78": -1536,
                "status": "success",
            },
            {
                "file": "/music/track2.mp3",
                "original_lufs": -12.0,
                "gain_db": -8.0,
                "gain_q78": -2048,
                "status": "success",
            },
            {
                "file": "/music/track3.flac",
                "original_lufs": None,
                "gain_db": None,
                "gain_q78": None,
                "status": "skipped",
            },
        ]

        generate_report(results, report_path)

        with open(report_path) as f:
            data = json.load(f)

        assert len(data) == 3
        assert data[0]["status"] == "success"
        assert data[1]["status"] == "success"
        assert data[2]["status"] == "skipped"

    def test_generate_report_with_errors(self, temp_dir: Path) -> None:
        """Should include error information in report."""
        report_path = temp_dir / "report.json"

        results = [
            {
                "file": "/music/corrupted.flac",
                "original_lufs": None,
                "gain_db": None,
                "gain_q78": None,
                "status": "error",
                "error": "Failed to measure LUFS: corrupted file",
            }
        ]

        generate_report(results, report_path)

        with open(report_path) as f:
            data = json.load(f)

        assert len(data) == 1
        assert data[0]["status"] == "error"
        assert "corrupted file" in data[0]["error"]

    def test_generate_report_creates_parent_directories(self, temp_dir: Path) -> None:
        """Should create parent directories if they don't exist."""
        report_path = temp_dir / "nested" / "dir" / "report.json"

        results = [
            {
                "file": "/music/track.flac",
                "original_lufs": -14.0,
                "gain_db": -6.0,
                "gain_q78": -1536,
                "status": "success",
            }
        ]

        generate_report(results, report_path)

        assert report_path.exists()

    def test_generate_report_empty_results(self, temp_dir: Path) -> None:
        """Should handle empty results list."""
        report_path = temp_dir / "report.json"

        generate_report([], report_path)

        with open(report_path) as f:
            data = json.load(f)

        assert data == []

    def test_generate_report_overwrites_existing(self, temp_dir: Path) -> None:
        """Should overwrite existing report file."""
        report_path = temp_dir / "report.json"

        # Write initial report
        results1 = [
            {
                "file": "/music/track1.flac",
                "original_lufs": -14.0,
                "gain_db": -6.0,
                "gain_q78": -1536,
                "status": "success",
            }
        ]
        generate_report(results1, report_path)

        # Overwrite with new report
        results2 = [
            {
                "file": "/music/track2.flac",
                "original_lufs": -12.0,
                "gain_db": -8.0,
                "gain_q78": -2048,
                "status": "success",
            }
        ]
        generate_report(results2, report_path)

        with open(report_path) as f:
            data = json.load(f)

        assert len(data) == 1
        assert data[0]["file"] == "/music/track2.flac"

    def test_generate_report_json_format(self, temp_dir: Path) -> None:
        """Should generate valid, formatted JSON."""
        report_path = temp_dir / "report.json"

        results = [
            {
                "file": "/music/track.flac",
                "original_lufs": -14.5,
                "gain_db": -5.5,
                "gain_q78": -1408,
                "status": "success",
            }
        ]

        generate_report(results, report_path)

        with open(report_path) as f:
            content = f.read()

        # Should be valid JSON
        json.loads(content)

        # Should be formatted with indentation
        assert "\n" in content
        assert "  " in content  # Indentation

    def test_generate_report_preserves_all_fields(self, temp_dir: Path) -> None:
        """Should preserve all fields from result dictionaries."""
        report_path = temp_dir / "report.json"

        results = [
            {
                "file": "/music/track.flac",
                "original_lufs": -14.0,
                "target_lufs": -20.0,
                "gain_db": -6.0,
                "gain_q78": -1536,
                "peak": 0.9,
                "status": "success",
                "extra_field": "extra_value",
            }
        ]

        generate_report(results, report_path)

        with open(report_path) as f:
            data = json.load(f)

        assert data[0]["file"] == "/music/track.flac"
        assert data[0]["original_lufs"] == -14.0
        assert data[0]["target_lufs"] == -20.0
        assert data[0]["gain_db"] == -6.0
        assert data[0]["gain_q78"] == -1536
        assert data[0]["peak"] == 0.9
        assert data[0]["status"] == "success"
        assert data[0]["extra_field"] == "extra_value"

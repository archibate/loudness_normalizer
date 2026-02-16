"""Tests for CLI interface."""

import subprocess
import sys
from pathlib import Path

import pytest

from loudness_normalizer.cli import create_parser, main, parse_args


class TestCreateParser:
    """Tests for create_parser function."""

    def test_parser_exists(self) -> None:
        """Should create an argument parser."""
        parser = create_parser()
        assert parser is not None

    def test_parser_help(self) -> None:
        """Should have help option."""
        parser = create_parser()
        with pytest.raises(SystemExit):
            parser.parse_args(["--help"])

    def test_parser_version(self) -> None:
        """Should have version option."""
        parser = create_parser()
        with pytest.raises(SystemExit):
            parser.parse_args(["--version"])


class TestParseArgs:
    """Tests for parse_args function."""

    def test_parse_args_default_target(self) -> None:
        """Should use -20 LUFS as default target."""
        args = parse_args(["music.flac"])
        assert args.target == -20.0

    def test_parse_args_custom_target(self) -> None:
        """Should parse custom target LUFS."""
        args = parse_args(["--target", "-16", "music.flac"])
        assert args.target == -16.0

    def test_parse_args_force(self) -> None:
        """Should parse force flag."""
        args = parse_args(["music.flac"])
        assert args.force is False

        args = parse_args(["--force", "music.flac"])
        assert args.force is True

    def test_parse_args_verbose(self) -> None:
        """Should parse verbose flag."""
        args = parse_args(["music.flac"])
        assert args.verbose is False

        args = parse_args(["--verbose", "music.flac"])
        assert args.verbose is True

    def test_parse_args_report(self) -> None:
        """Should parse report path."""
        args = parse_args(["music.flac"])
        assert args.report is None

        args = parse_args(["--report", "report.json", "music.flac"])
        assert args.report == "report.json"

    def test_parse_args_single_file(self) -> None:
        """Should parse single file path."""
        args = parse_args(["music.flac"])
        assert len(args.paths) == 1
        assert args.paths[0] == "music.flac"

    def test_parse_args_multiple_paths(self) -> None:
        """Should parse multiple paths."""
        args = parse_args(["music1.flac", "music2.mp3", "/music/album"])
        assert len(args.paths) == 3

    def test_parse_args_no_paths(self) -> None:
        """Should require at least one path."""
        parser = create_parser()
        with pytest.raises(SystemExit):
            parser.parse_args([])

    def test_parse_args_combined_flags(self) -> None:
        """Should parse combined flags."""
        args = parse_args(
            [
                "--target",
                "-18",
                "--force",
                "--verbose",
                "--report",
                "out.json",
                "music.flac",
            ]
        )
        assert args.target == -18.0
        assert args.force is True
        assert args.verbose is True
        assert args.report == "out.json"
        assert args.paths == ["music.flac"]


class TestMain:
    """Tests for main function."""

    def test_main_single_file(self, flac_file: Path) -> None:
        """Should process single file."""
        exit_code = main(["str(flac_file)"])
        assert exit_code == 0

    def test_main_directory(self, temp_dir: Path, flac_file_factory) -> None:
        """Should process directory."""
        import shutil

        flac = flac_file_factory("track")
        shutil.move(str(flac), str(temp_dir / "track.flac"))

        exit_code = main([str(temp_dir)])
        assert exit_code == 0

    def test_main_with_report(self, temp_dir: Path, flac_file_factory) -> None:
        """Should generate report when requested."""
        import shutil

        flac = flac_file_factory("track")
        shutil.move(str(flac), str(temp_dir / "track.flac"))

        report_path = temp_dir / "report.json"
        exit_code = main(["--report", str(report_path), str(temp_dir)])

        assert exit_code == 0
        assert report_path.exists()

    def test_main_force_mode(self, flac_file: Path) -> None:
        """Should force re-tagging."""
        # First run
        main([str(flac_file)])

        # Second run with force
        exit_code = main(["--force", str(flac_file)])
        assert exit_code == 0

    def test_main_custom_target(self, flac_file: Path) -> None:
        """Should use custom target LUFS."""
        exit_code = main(["--target", "-16", str(flac_file)])
        assert exit_code == 0

    def test_main_verbose(self, flac_file: Path, capsys) -> None:
        """Should show verbose output."""
        exit_code = main(["--verbose", str(flac_file)])
        assert exit_code == 0

        captured = capsys.readouterr()
        # Should show some output in verbose mode
        assert len(captured.out) > 0 or len(captured.err) > 0

    def test_main_nonexistent_path(self, temp_dir: Path) -> None:
        """Should handle nonexistent path gracefully."""
        nonexistent = temp_dir / "nonexistent"
        exit_code = main([str(nonexistent)])
        # Should not crash, may return 0 since no files to process
        assert isinstance(exit_code, int)

    def test_main_no_files_found(self, temp_dir: Path) -> None:
        """Should handle case with no audio files."""
        exit_code = main([str(temp_dir)])
        assert exit_code == 0

    def test_main_help(self, capsys) -> None:
        """Should show help message."""
        with pytest.raises(SystemExit) as exc_info:
            main(["--help"])

        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert (
            "loudness-normalizer" in captured.out.lower()
            or "usage" in captured.out.lower()
        )

    def test_main_version(self, capsys) -> None:
        """Should show version."""
        with pytest.raises(SystemExit) as exc_info:
            main(["--version"])

        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        # Version should be shown
        assert "1.0.0" in captured.out or "1.0.0" in captured.err


class TestCLIIntegration:
    """Integration tests for CLI via subprocess."""

    def test_cli_help(self) -> None:
        """Should show help when run with --help."""
        result = subprocess.run(
            [sys.executable, "-m", "loudness_normalizer", "--help"],
            capture_output=True,
            text=True,
        )

        assert result.returncode == 0
        assert "loudness" in result.stdout.lower() or "usage" in result.stdout.lower()

    def test_cli_version(self) -> None:
        """Should show version when run with --version."""
        result = subprocess.run(
            [sys.executable, "-m", "loudness_normalizer", "--version"],
            capture_output=True,
            text=True,
        )

        assert result.returncode == 0
        assert "1.0.0" in result.stdout or "1.0.0" in result.stderr

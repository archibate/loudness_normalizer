"""Integration tests for loudness-normalizer.

These tests verify that all modules work together correctly.
"""

import json
from pathlib import Path

import pytest
from mutagen.flac import FLAC
from mutagen.id3 import TXXX
from mutagen.mp3 import MP3


class TestIntegration:
    """Integration tests for complete workflows."""

    def test_process_single_flac(self, temp_dir: Path, flac_file_factory) -> None:
        """Process single FLAC file, verify LUFS measurement and tag."""
        from loudness_normalizer.processor import process_file

        flac = flac_file_factory("track")

        result = process_file(flac, target_lufs=-20.0, force=False)

        # Verify result
        assert result["status"] == "success"
        assert "original_lufs" in result
        assert "gain_db" in result
        assert "gain_q78" in result

        # Verify tag was added
        audio = FLAC(str(flac))
        assert "R128_TRACK_GAIN" in audio.tags
        assert audio.tags["R128_TRACK_GAIN"][0] == str(result["gain_q78"])

    def test_process_single_mp3(self, temp_dir: Path, mp3_file_factory) -> None:
        """Process single MP3 file, verify LUFS measurement and tags."""
        from loudness_normalizer.processor import process_file

        mp3 = mp3_file_factory("track")

        result = process_file(mp3, target_lufs=-20.0, force=False)

        # Verify result
        assert result["status"] == "success"
        assert "original_lufs" in result
        assert "gain_db" in result

        # Verify tags were added
        audio = MP3(str(mp3))
        gain_found = False
        peak_found = False
        for frame in audio.tags.values():
            if isinstance(frame, TXXX):
                if frame.desc == "REPLAYGAIN_TRACK_GAIN":
                    gain_found = True
                elif frame.desc == "REPLAYGAIN_TRACK_PEAK":
                    peak_found = True

        assert gain_found, "REPLAYGAIN_TRACK_GAIN not found"
        assert peak_found, "REPLAYGAIN_TRACK_PEAK not found"

    def test_process_directory(
        self, temp_dir: Path, flac_file_factory, mp3_file_factory
    ) -> None:
        """Batch process directory with multiple files."""
        import shutil

        from loudness_normalizer.cli import main

        # Create files
        flac = flac_file_factory("track1")
        mp3 = mp3_file_factory("track2")

        shutil.move(str(flac), str(temp_dir / "track1.flac"))
        shutil.move(str(mp3), str(temp_dir / "track2.mp3"))

        # Process directory
        exit_code = main([str(temp_dir)])

        assert exit_code == 0

    def test_skip_tagged_file(self, temp_dir: Path, flac_file_factory) -> None:
        """Skip files with existing tags (default behavior)."""
        from loudness_normalizer.processor import process_file

        flac = flac_file_factory("track")

        # First processing
        result1 = process_file(flac, target_lufs=-20.0, force=False)
        assert result1["status"] == "success"

        # Second processing - should skip
        result2 = process_file(flac, target_lufs=-20.0, force=False)
        assert result2["status"] == "skipped"

    def test_force_retag(self, temp_dir: Path, flac_file_factory) -> None:
        """Force re-tagging with --force flag."""
        from loudness_normalizer.processor import process_file

        flac = flac_file_factory("track")

        # First processing
        result1 = process_file(flac, target_lufs=-20.0, force=False)
        assert result1["status"] == "success"

        # Second processing with force - should succeed
        result2 = process_file(flac, target_lufs=-20.0, force=True)
        assert result2["status"] == "success"

    def test_generate_report(self, temp_dir: Path, flac_file_factory) -> None:
        """Generate JSON report with --report option."""
        import shutil

        from loudness_normalizer.cli import main

        flac = flac_file_factory("track")
        shutil.move(str(flac), str(temp_dir / "track.flac"))

        report_path = temp_dir / "report.json"

        exit_code = main(["--report", str(report_path), str(temp_dir)])

        assert exit_code == 0
        assert report_path.exists()

        # Verify report content
        with open(report_path) as f:
            report = json.load(f)

        assert len(report) == 1
        assert report[0]["status"] == "success"

    def test_handle_corrupted_file(self, temp_dir: Path, flac_file_factory) -> None:
        """Handle corrupted file gracefully, continue processing."""
        import shutil

        from loudness_normalizer.processor import process_batch

        # Create valid file
        flac = flac_file_factory("valid")
        shutil.move(str(flac), str(temp_dir / "valid.flac"))

        # Create corrupted file
        corrupted = temp_dir / "corrupted.flac"
        corrupted.write_text("not audio")

        # Process both files
        results = process_batch(
            [corrupted, temp_dir / "valid.flac"],
            target_lufs=-20.0,
            force=False,
            verbose=False,
        )

        # Should have results for both files
        assert len(results) == 2

        statuses = {r["file"]: r["status"] for r in results}
        assert statuses[str(corrupted)] == "error"
        assert statuses[str(temp_dir / "valid.flac")] == "success"

    def test_unsupported_format(self, temp_dir: Path) -> None:
        """Skip unsupported file formats."""
        from loudness_normalizer.processor import process_file

        # Create unsupported file
        unsupported = temp_dir / "track.wav"
        unsupported.write_text("not audio")

        result = process_file(unsupported, target_lufs=-20.0, force=False)

        assert result["status"] == "skipped"

    def test_custom_target_lufs(self, temp_dir: Path, flac_file_factory) -> None:
        """Use custom target LUFS value."""
        from loudness_normalizer.processor import process_file

        flac = flac_file_factory("track")

        # Process with -16 LUFS target
        result = process_file(flac, target_lufs=-16.0, force=False)

        assert result["status"] == "success"
        assert result["target_lufs"] == -16.0
        # With -16 target, gain should be different from -20 target

    def test_complete_workflow(self, temp_dir: Path, flac_file_factory) -> None:
        """Test complete workflow from scan to report."""
        import shutil

        from loudness_normalizer.cli import main

        # Create directory structure
        music_dir = temp_dir / "music"
        album_dir = music_dir / "album"
        album_dir.mkdir(parents=True)

        # Create files
        for i, name in enumerate(["track1", "track2"]):
            flac = flac_file_factory(name)
            shutil.move(str(flac), str(album_dir / f"{name}.flac"))

        report_path = temp_dir / "report.json"

        # Run full workflow
        exit_code = main(
            [
                "--target",
                "-18",
                "--verbose",
                "--report",
                str(report_path),
                str(music_dir),
            ]
        )

        assert exit_code == 0
        assert report_path.exists()

        # Verify all files were processed
        with open(report_path) as f:
            report = json.load(f)

        assert len(report) == 2
        assert all(r["target_lufs"] == -18.0 for r in report)

    def test_cli_with_multiple_paths(
        self, temp_dir: Path, flac_file_factory, mp3_file_factory
    ) -> None:
        """Test CLI with multiple input paths."""
        import shutil

        from loudness_normalizer.cli import main

        # Create files in different directories
        dir1 = temp_dir / "dir1"
        dir2 = temp_dir / "dir2"
        dir1.mkdir()
        dir2.mkdir()

        flac = flac_file_factory("track1")
        mp3 = mp3_file_factory("track2")

        shutil.move(str(flac), str(dir1 / "track1.flac"))
        shutil.move(str(mp3), str(dir2 / "track2.mp3"))

        # Process both directories
        exit_code = main([str(dir1), str(dir2)])

        assert exit_code == 0

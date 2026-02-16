"""Tests for main processing logic."""

from pathlib import Path

import pytest

from loudness_normalizer.processor import process_batch, process_file


class TestProcessFile:
    """Tests for process_file function."""

    def test_process_file_flac_success(self, flac_file: Path) -> None:
        """Should successfully process a FLAC file."""
        result = process_file(flac_file, target_lufs=-20.0, force=False)

        assert result["status"] == "success"
        assert result["file"] == str(flac_file)
        assert "original_lufs" in result
        assert "gain_db" in result
        assert "gain_q78" in result
        assert isinstance(result["original_lufs"], float)
        assert isinstance(result["gain_db"], float)
        assert isinstance(result["gain_q78"], int)

    def test_process_file_mp3_success(self, mp3_file: Path) -> None:
        """Should successfully process an MP3 file."""
        result = process_file(mp3_file, target_lufs=-20.0, force=False)

        assert result["status"] == "success"
        assert result["file"] == str(mp3_file)
        assert "original_lufs" in result
        assert "gain_db" in result
        assert "peak" in result

    def test_process_file_skip_tagged(self, tagged_flac_file: Path) -> None:
        """Should skip files with existing tags."""
        result = process_file(tagged_flac_file, target_lufs=-20.0, force=False)

        assert result["status"] == "skipped"
        assert result["file"] == str(tagged_flac_file)

    def test_process_file_force_retag(self, tagged_flac_file: Path) -> None:
        """Should re-process tagged files with force=True."""
        result = process_file(tagged_flac_file, target_lufs=-20.0, force=True)

        assert result["status"] == "success"
        assert result["file"] == str(tagged_flac_file)

    def test_process_file_custom_target(self, flac_file: Path) -> None:
        """Should use custom target LUFS."""
        result = process_file(flac_file, target_lufs=-16.0, force=False)

        assert result["status"] == "success"
        assert result["target_lufs"] == -16.0

    def test_process_file_corrupted(self, corrupted_file: Path) -> None:
        """Should handle corrupted files gracefully."""
        result = process_file(corrupted_file, target_lufs=-20.0, force=False)

        assert result["status"] == "error"
        assert "error" in result

    def test_process_file_unsupported_format(self, temp_dir: Path) -> None:
        """Should skip unsupported file formats."""
        unsupported_file = temp_dir / "test.wav"
        unsupported_file.write_text("not audio")

        result = process_file(unsupported_file, target_lufs=-20.0, force=False)

        assert result["status"] == "skipped"
        assert "unsupported" in result.get("error", "").lower()

    def test_process_file_nonexistent(self, temp_dir: Path) -> None:
        """Should handle nonexistent files."""
        nonexistent = temp_dir / "nonexistent.flac"

        result = process_file(nonexistent, target_lufs=-20.0, force=False)

        assert result["status"] == "error"


class TestProcessBatch:
    """Tests for process_batch function."""

    def test_process_batch_multiple_files(
        self, temp_dir: Path, flac_file_factory, mp3_file_factory
    ) -> None:
        """Should process multiple files in batch."""
        import shutil

        flac = flac_file_factory("track1")
        mp3 = mp3_file_factory("track2")

        flac_path = temp_dir / "track1.flac"
        mp3_path = temp_dir / "track2.mp3"

        shutil.move(str(flac), str(flac_path))
        shutil.move(str(mp3), str(mp3_path))

        results = process_batch(
            [flac_path, mp3_path],
            target_lufs=-20.0,
            force=False,
            verbose=False,
        )

        assert len(results) == 2
        assert all(r["status"] == "success" for r in results)

    def test_process_batch_with_error(self, temp_dir: Path, flac_file_factory) -> None:
        """Should continue processing after error."""
        import shutil

        flac = flac_file_factory("valid")
        flac_path = temp_dir / "valid.flac"
        shutil.move(str(flac), str(flac_path))

        # Create corrupted file
        corrupted = temp_dir / "corrupted.flac"
        corrupted.write_text("not audio")

        results = process_batch(
            [corrupted, flac_path],
            target_lufs=-20.0,
            force=False,
            verbose=False,
        )

        assert len(results) == 2
        statuses = [r["status"] for r in results]
        assert "error" in statuses
        assert "success" in statuses

    def test_process_batch_empty_list(self) -> None:
        """Should handle empty file list."""
        results = process_batch(
            [],
            target_lufs=-20.0,
            force=False,
            verbose=False,
        )

        assert results == []

    def test_process_batch_with_skip(self, temp_dir: Path, flac_file_factory) -> None:
        """Should correctly report skipped files."""
        import shutil

        flac = flac_file_factory("track")
        flac_path = temp_dir / "track.flac"
        shutil.move(str(flac), str(flac_path))

        # Process first time
        process_batch(
            [flac_path],
            target_lufs=-20.0,
            force=False,
            verbose=False,
        )

        # Process again - should skip
        results = process_batch(
            [flac_path],
            target_lufs=-20.0,
            force=False,
            verbose=False,
        )

        assert results[0]["status"] == "skipped"

    def test_process_batch_force_all(self, temp_dir: Path, flac_file_factory) -> None:
        """Should re-process all files with force=True."""
        import shutil

        flac = flac_file_factory("track")
        flac_path = temp_dir / "track.flac"
        shutil.move(str(flac), str(flac_path))

        # Process first time
        process_batch(
            [flac_path],
            target_lufs=-20.0,
            force=False,
            verbose=False,
        )

        # Process with force - should succeed again
        results = process_batch(
            [flac_path],
            target_lufs=-20.0,
            force=True,
            verbose=False,
        )

        assert results[0]["status"] == "success"

    def test_process_batch_verbose(
        self, temp_dir: Path, flac_file_factory, capsys
    ) -> None:
        """Should show verbose output when enabled."""
        import shutil

        flac = flac_file_factory("track")
        flac_path = temp_dir / "track.flac"
        shutil.move(str(flac), str(flac_path))

        process_batch(
            [flac_path],
            target_lufs=-20.0,
            force=False,
            verbose=True,
        )

        captured = capsys.readouterr()
        # Should output file info in verbose mode
        assert str(flac_path) in captured.out or "LUFS" in captured.out

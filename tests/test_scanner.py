"""Tests for file scanning functions."""

from pathlib import Path

import pytest

from loudness_normalizer.scanner import scan_files


class TestScanFiles:
    """Tests for scan_files function."""

    def test_scan_flac_files(self, temp_dir: Path, flac_file_factory) -> None:
        """Should find all FLAC files in directory."""
        # Create FLAC files
        flac1 = flac_file_factory("track1")
        flac2 = flac_file_factory("track2")

        # Move to temp directory
        import shutil

        flac1_new = temp_dir / "track1.flac"
        flac2_new = temp_dir / "track2.flac"
        shutil.move(str(flac1), str(flac1_new))
        shutil.move(str(flac2), str(flac2_new))

        files = scan_files([temp_dir])

        assert len(files) == 2
        assert flac1_new in files
        assert flac2_new in files

    def test_scan_mp3_files(self, temp_dir: Path, mp3_file_factory) -> None:
        """Should find all MP3 files in directory."""
        # Create MP3 files
        mp3_1 = mp3_file_factory("track1")
        mp3_2 = mp3_file_factory("track2")

        # Move to temp directory
        import shutil

        mp3_1_new = temp_dir / "track1.mp3"
        mp3_2_new = temp_dir / "track2.mp3"
        shutil.move(str(mp3_1), str(mp3_1_new))
        shutil.move(str(mp3_2), str(mp3_2_new))

        files = scan_files([temp_dir])

        assert len(files) == 2
        assert mp3_1_new in files
        assert mp3_2_new in files

    def test_scan_recursive(self, temp_dir: Path, flac_file_factory) -> None:
        """Should recursively scan subdirectories."""
        import shutil

        # Create nested directory structure
        subdir1 = temp_dir / "album1"
        subdir2 = temp_dir / "album2"
        subdir1.mkdir()
        subdir2.mkdir()

        # Create FLAC files in different directories
        flac1 = flac_file_factory("root_track")
        flac2 = flac_file_factory("album1_track")
        flac3 = flac_file_factory("album2_track")

        shutil.move(str(flac1), str(temp_dir / "root_track.flac"))
        shutil.move(str(flac2), str(subdir1 / "album1_track.flac"))
        shutil.move(str(flac3), str(subdir2 / "album2_track.flac"))

        files = scan_files([temp_dir])

        assert len(files) == 3
        assert temp_dir / "root_track.flac" in files
        assert subdir1 / "album1_track.flac" in files
        assert subdir2 / "album2_track.flac" in files

    def test_scan_mixed_formats(
        self, temp_dir: Path, flac_file_factory, mp3_file_factory
    ) -> None:
        """Should handle mixed FLAC and MP3 files."""
        import shutil

        flac = flac_file_factory("flac_track")
        mp3 = mp3_file_factory("mp3_track")

        shutil.move(str(flac), str(temp_dir / "flac_track.flac"))
        shutil.move(str(mp3), str(temp_dir / "mp3_track.mp3"))

        files = scan_files([temp_dir])

        assert len(files) == 2
        assert temp_dir / "flac_track.flac" in files
        assert temp_dir / "mp3_track.mp3" in files

    def test_scan_empty_directory(self, temp_dir: Path) -> None:
        """Should handle empty directory."""
        files = scan_files([temp_dir])

        assert files == []

    def test_scan_single_file(self, flac_file: Path) -> None:
        """Should handle single file path."""
        files = scan_files([flac_file])

        assert len(files) == 1
        assert flac_file in files

    def test_scan_multiple_paths(
        self, temp_dir: Path, flac_file_factory, mp3_file_factory
    ) -> None:
        """Should handle multiple input paths."""
        import shutil

        dir1 = temp_dir / "dir1"
        dir2 = temp_dir / "dir2"
        dir1.mkdir()
        dir2.mkdir()

        flac = flac_file_factory("flac_track")
        mp3 = mp3_file_factory("mp3_track")

        shutil.move(str(flac), str(dir1 / "flac_track.flac"))
        shutil.move(str(mp3), str(dir2 / "mp3_track.mp3"))

        files = scan_files([dir1, dir2])

        assert len(files) == 2
        assert dir1 / "flac_track.flac" in files
        assert dir2 / "mp3_track.mp3" in files

    def test_scan_skips_unsupported_formats(self, temp_dir: Path) -> None:
        """Should skip unsupported file formats."""
        # Create files with unsupported extensions
        (temp_dir / "track.wav").write_text("not audio")
        (temp_dir / "track.ogg").write_text("not audio")
        (temp_dir / "track.aac").write_text("not audio")
        (temp_dir / "readme.txt").write_text("not audio")

        files = scan_files([temp_dir])

        assert files == []

    def test_scan_nonexistent_path(self, temp_dir: Path) -> None:
        """Should handle nonexistent path gracefully."""
        nonexistent = temp_dir / "nonexistent"

        # Should not raise an error, just skip the nonexistent path
        files = scan_files([nonexistent])

        assert files == []

    def test_scan_case_insensitive_extensions(
        self, temp_dir: Path, flac_file_factory
    ) -> None:
        """Should handle files with different case extensions."""
        import shutil

        flac = flac_file_factory("track")
        # Create files with different case extensions
        shutil.move(str(flac), str(temp_dir / "track.flac"))

        # Rename to uppercase extension
        (temp_dir / "track.flac").rename(temp_dir / "TRACK.FLAC")

        files = scan_files([temp_dir])

        assert len(files) == 1
        assert temp_dir / "TRACK.FLAC" in files

    def test_scan_symlink_to_directory(self, temp_dir: Path, flac_file_factory) -> None:
        """Should follow symlinks to directories."""
        import shutil

        real_dir = temp_dir / "real"
        real_dir.mkdir()

        flac = flac_file_factory("track")
        shutil.move(str(flac), str(real_dir / "track.flac"))

        # Create symlink
        link_dir = temp_dir / "link"
        link_dir.symlink_to(real_dir)

        files = scan_files([link_dir])

        # Should find the file through the symlink
        assert len(files) == 1

    def test_scan_returns_sorted_list(self, temp_dir: Path, flac_file_factory) -> None:
        """Should return files in sorted order."""
        import shutil

        for name in ["z_track", "a_track", "m_track"]:
            flac = flac_file_factory(name)
            shutil.move(str(flac), str(temp_dir / f"{name}.flac"))

        files = scan_files([temp_dir])

        # Should be sorted
        assert files == sorted(files)

    def test_scan_deduplicates_files(self, temp_dir: Path, flac_file_factory) -> None:
        """Should deduplicate files when same path is specified multiple times."""
        import shutil

        flac = flac_file_factory("track")
        shutil.move(str(flac), str(temp_dir / "track.flac"))

        # Pass the same file twice
        files = scan_files([temp_dir / "track.flac", temp_dir / "track.flac"])

        assert len(files) == 1

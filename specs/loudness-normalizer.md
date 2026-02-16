# Specification: Loudness Normalizer

## Metadata
- **Version**: 1.0.3
- **Status**: Realized
- **Author**: Spec-Write Agent
- **Created**: 2026-02-16
- **Last Updated**: 2026-02-16

## Overview

Loudness Normalizer is a command-line tool designed to tag FLAC and MP3 audio files with loudness normalization metadata (ReplayGain/R128) for consistent playback volume across songs. Unlike audio normalization that modifies the actual audio data, this tool only adds metadata tags, preserving the original audio quality while enabling compatible players (VLC, Poweramp, etc.) to adjust playback volume automatically.

### Target Users
Music enthusiasts who want consistent volume when switching between songs in their music library.

### Core Principles
- **Lossless Processing**: Only metadata tagging, no audio modification
- **Accuracy**: Precise LUFS measurement using industry-standard algorithms
- **Flexibility**: Configurable target loudness with sensible defaults
- **Reliability**: Graceful error handling without crashing

## Requirements

### Functional Requirements

#### Audio Processing
- **FR-1**: System shall measure LUFS (Loudness Units Full Scale) for FLAC files using pyloudnorm + soundfile
- **FR-2**: System shall measure LUFS for MP3 files using FFmpeg subprocess
- **FR-3**: System shall support configurable target LUFS (default: -20 LUFS)
- **FR-4**: System shall calculate gain values based on the difference between measured and target LUFS

#### Metadata Tagging
- **FR-5**: System shall tag FLAC files with R128_TRACK_GAIN in Q7.8 fixed-point format
- **FR-6**: System shall tag MP3 files with REPLAYGAIN_TRACK_GAIN and REPLAYGAIN_TRACK_PEAK in ID3v2 TXXX frames
- **FR-7**: System shall preserve existing metadata when adding loudness tags
- **FR-8**: System shall skip files with existing loudness tags by default
- **FR-9**: System shall support `--force` flag to recalculate and overwrite existing tags

#### File Handling
- **FR-10**: System shall recursively scan directories for FLAC and MP3 files
- **FR-11**: System shall support processing single files
- **FR-12**: System shall skip unsupported file formats gracefully
- **FR-13**: System shall handle corrupted audio files without crashing

#### CLI Interface
- **FR-14**: System shall provide `--help` option to display usage information
- **FR-15**: System shall provide `--version` option to display version number
- **FR-16**: System shall provide `--target` option to specify target LUFS
- **FR-17**: System shall provide `--force` option to overwrite existing tags
- **FR-18**: System shall provide `--verbose` option for detailed per-file output
- **FR-19**: System shall provide `--report` option to generate JSON report

#### Output
- **FR-20**: System shall display progress bar during batch processing
- **FR-21**: System shall display concise summary after processing
- **FR-22**: System shall show per-file LUFS values in verbose mode
- **FR-23**: System shall generate JSON report with file path, original LUFS, gain value, and processing status

### Non-functional Requirements

#### Performance
- **NFR-1**: System shall process audio files efficiently with minimal memory overhead
- **NFR-2**: Progress bar shall update smoothly during batch processing

#### Reliability
- **NFR-3**: System shall not crash on corrupted or invalid audio files
- **NFR-4**: System shall continue processing remaining files after encountering an error
- **NFR-5**: System shall provide clear error messages for failed operations

#### Compatibility
- **NFR-6**: System shall require Python 3.10 or higher (for pytest 9.x compatibility)
- **NFR-7**: System shall require FFmpeg 4.0 or higher as a system dependency for MP3 processing
- **NFR-8**: Generated tags shall be compatible with VLC and Poweramp media players

#### Usability
- **NFR-9**: CLI shall follow standard Unix conventions for options and arguments
- **NFR-10**: Default settings shall work for most common use cases
- **NFR-11**: Error messages shall be clear and actionable

#### Maintainability
- **NFR-12**: Code shall be modular with clear separation of concerns
- **NFR-13**: Test coverage shall be comprehensive (unit, integration, E2E)

## Technical Specification

### Technology Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.10+ |
| CLI Framework | argparse (standard library) |
| LUFS Measurement (FLAC) | pyloudnorm + soundfile |
| LUFS Measurement (MP3) | FFmpeg (subprocess) |
| Metadata Tagging | mutagen |
| Progress Display | tqdm |
| Testing | pytest |

### References

- pyloudnorm Academic Paper: https://csteinmetz1.github.io/pyloudnorm-eval/paper/pyloudnorm_preprint.pdf

### CLI Interface

```
usage: loudness-normalizer [-h] [--version] [--target TARGET] [--force]
                           [--verbose] [--report REPORT]
                           path [path ...]

Tag FLAC and MP3 files with loudness normalization metadata.

positional arguments:
  path             Path to file or directory to process

options:
  -h, --help       Show help message and exit
  --version        Show program version and exit
  --target TARGET  Target LUFS (default: -20)
  --force          Recalculate and overwrite existing tags
  --verbose        Show detailed per-file information
  --report REPORT  Generate JSON report to specified file
```

### Tag Formats

#### FLAC (R128_TRACK_GAIN)
- **Storage**: Vorbis Comment
- **Format**: Q7.8 fixed-point integer (string representation)
- **Unit**: 1/256 LU (256 = 1 dB)
- **Formula**: `gain = round((target_lufs - measured_lufs) * 256)`
- **Example**: -1536 corresponds to -6 dB gain

#### MP3 (ReplayGain)
- **Storage**: ID3v2 TXXX frame
- **REPLAYGAIN_TRACK_GAIN**: String "-X.XX dB"
- **REPLAYGAIN_TRACK_PEAK**: Linear amplitude (0-1)
- **Formula**: `gain = target_lufs - measured_lufs`

### Project Structure

```
loudness-normalizer/
├── src/
│   └── loudness_normalizer/
│       ├── __init__.py
│       ├── __main__.py          # Entry point
│       ├── cli.py               # CLI argument parsing
│       ├── lufs.py              # LUFS measurement
│       ├── gain.py              # Gain calculation and conversion
│       ├── tagger.py            # Metadata tagging (FLAC/MP3)
│       ├── scanner.py           # File scanning
│       ├── processor.py         # Main processing logic
│       └── report.py            # Report generation
├── tests/
│   ├── conftest.py              # Pytest fixtures
│   ├── fixtures/                # Test audio files
│   ├── test_lufs.py
│   ├── test_gain.py
│   ├── test_tagger.py
│   ├── test_scanner.py
│   ├── test_processor.py
│   ├── test_cli.py
│   └── test_integration.py
├── specs/
│   └── loudness-normalizer.md
├── pyproject.toml
├── README.md
└── LICENSE
```

## Test Steps

### Testing Strategy

The project follows Test-Driven Development (TDD) with three levels of testing:
- **Unit Tests**: Test individual functions and modules in isolation
- **Integration Tests**: Test module interactions and file processing
- **E2E Tests**: Test complete CLI workflows

### Unit Tests

```bash
# Run all unit tests
pytest tests/

# Run with coverage
pytest tests/ --cov=src/loudness_normalizer --cov-report=term-missing

# Run specific test module
pytest tests/test_lufs.py -v
```

#### Test Categories

**1. LUFS Measurement Tests (`test_lufs.py`)**
- `test_measure_flac_lufs`: Measure FLAC LUFS accurately within tolerance
- `test_measure_mp3_lufs`: Measure MP3 LUFS via FFmpeg accurately
- `test_measure_corrupted_file`: Handle corrupted files gracefully
- `test_measure_stereo_audio`: Handle stereo audio correctly
- `test_measure_mono_audio`: Handle mono audio correctly

**2. Gain Calculation Tests (`test_gain.py`)**
- `test_db_to_q78`: Convert dB to Q7.8 format correctly
- `test_q78_to_db`: Convert Q7.8 to dB format correctly
- `test_calculate_gain`: Calculate gain from LUFS difference
- `test_calculate_gain_positive`: Handle positive gain (file too quiet)
- `test_calculate_gain_negative`: Handle negative gain (file too loud)
- `test_calculate_gain_zero`: Handle zero gain (already at target)

**3. Tagger Tests (`test_tagger.py`)**
- `test_tag_flac_r128`: Write FLAC R128 tag correctly
- `test_tag_mp3_replaygain`: Write MP3 ReplayGain tags correctly
- `test_has_existing_flac_tag`: Detect existing R128 tag
- `test_has_existing_mp3_tag`: Detect existing ReplayGain tags
- `test_preserve_existing_metadata`: Preserve other metadata when tagging
- `test_overwrite_tag`: Overwrite existing tag with force mode

**4. Scanner Tests (`test_scanner.py`)**
- `test_scan_flac_files`: Find all FLAC files in directory
- `test_scan_mp3_files`: Find all MP3 files in directory
- `test_scan_recursive`: Recursively scan subdirectories
- `test_scan_mixed_formats`: Handle mixed FLAC and MP3 files
- `test_scan_empty_directory`: Handle empty directory
- `test_scan_nonexistent_path`: Handle nonexistent path gracefully

**5. CLI Tests (`test_cli.py`)**
- `test_parse_args_default`: Parse default arguments
- `test_parse_args_custom_target`: Parse custom target LUFS
- `test_parse_args_force`: Parse force flag
- `test_parse_args_verbose`: Parse verbose flag
- `test_parse_args_report`: Parse report path
- `test_parse_args_multiple_paths`: Parse multiple input paths

### Integration Tests

```bash
# Run integration tests
pytest tests/test_integration.py -v
```

#### Test Scenarios

| Test Case | Description |
|-----------|-------------|
| `test_process_single_flac` | Process single FLAC file, verify LUFS measurement and tag |
| `test_process_single_mp3` | Process single MP3 file, verify LUFS measurement and tags |
| `test_process_directory` | Batch process directory with multiple files |
| `test_skip_tagged_file` | Skip files with existing tags (default behavior) |
| `test_force_retag` | Force re-tagging with `--force` flag |
| `test_generate_report` | Generate JSON report with `--report` option |
| `test_handle_corrupted_file` | Handle corrupted file gracefully, continue processing |
| `test_unsupported_format` | Skip unsupported file formats |
| `test_custom_target_lufs` | Use custom target LUFS value |

### E2E Tests

```bash
# Run E2E tests (requires installed package)
pip install -e .
pytest tests/test_cli_e2e.py -v
```

#### Test Scenarios

| Test Case | CLI Command | Expected Result |
|-----------|-------------|-----------------|
| `test_cli_help` | `loudness-normalizer --help` | Display usage information |
| `test_cli_version` | `loudness-normalizer --version` | Display version number |
| `test_cli_single_file` | `loudness-normalizer track.flac` | Process single file |
| `test_cli_directory` | `loudness-normalizer /music` | Process directory |
| `test_cli_with_report` | `loudness-normalizer --report out.json /music` | Generate report |
| `test_cli_verbose_output` | `loudness-normalizer --verbose /music` | Show detailed output |
| `test_cli_force_mode` | `loudness-normalizer --force /music` | Overwrite existing tags |
| `test_cli_custom_target` | `loudness-normalizer --target -16 /music` | Use custom target |

### Manual Test Steps

#### Prerequisites
1. Ensure Python 3.10+ is installed
2. Ensure FFmpeg 4.0+ is installed and available in PATH
3. Install the package: `pip install -e .`

#### Test Scenario 1: Basic FLAC Processing

```bash
# Create test directory with FLAC file
mkdir -p test_music
# (Place a FLAC file named "test.flac" in test_music)

# Run loudness-normalizer
loudness-normalizer test_music/test.flac

# Verify tag was added
ffprobe -show_tags test_music/test.flac | grep R128_TRACK_GAIN
```

**Expected Result**: R128_TRACK_GAIN tag is present with correct Q7.8 value.

#### Test Scenario 2: Basic MP3 Processing

```bash
# Run on MP3 file
loudness-normalizer test_music/test.mp3

# Verify tags were added
ffprobe -show_tags test_music/test.mp3 | grep REPLAYGAIN
```

**Expected Result**: REPLAYGAIN_TRACK_GAIN and REPLAYGAIN_TRACK_PEAK tags are present.

#### Test Scenario 3: Batch Processing

```bash
# Run on directory
loudness-normalizer test_music/

# Verify progress bar is shown
# Verify all FLAC and MP3 files are tagged
```

**Expected Result**: All FLAC and MP3 files are processed with progress bar displayed.

#### Test Scenario 4: Verbose Output

```bash
loudness-normalizer --verbose test_music/test.flac
```

**Expected Result**: Detailed output showing:
- Original LUFS value
- Target LUFS value
- Calculated gain value
- Processing status

#### Test Scenario 5: Generate Report

```bash
loudness-normalizer --report report.json test_music/

# View report
cat report.json
```

**Expected Result**: JSON report file containing:
- File paths
- Original LUFS values
- Gain values
- Processing status (success/skipped/error)

#### Test Scenario 6: Force Re-tag

```bash
# First run
loudness-normalizer test_music/test.flac

# Second run (should skip)
loudness-normalizer test_music/test.flac
# Output should show "skipped"

# Force re-tag
loudness-normalizer --force test_music/test.flac
# Output should show "updated"
```

**Expected Result**: Default run skips tagged files; `--force` overwrites.

#### Test Scenario 7: Custom Target LUFS

```bash
loudness-normalizer --target -16 test_music/test.flac

# Verify gain calculation is different from default -20 LUFS
```

**Expected Result**: Gain value corresponds to -16 LUFS target.

#### Test Scenario 8: Handle Corrupted File

```bash
# Create corrupted file
echo "not audio" > test_music/corrupted.flac

loudness-normalizer test_music/corrupted.flac
```

**Expected Result**: Error message displayed, program continues without crash.

## Acceptance Criteria

### AC-1: Process Single FLAC File
```gherkin
Scenario: Process single FLAC file
  Given a FLAC file without R128 tags with current loudness of -14 LUFS
  When I run "loudness-normalizer music/track.flac"
  Then the file should have R128_TRACK_GAIN tag added
  And the tag value should be -1536 (corresponding to -6 dB gain for -20 LUFS target)
  And the terminal should show success message
```

### AC-2: Process Single MP3 File
```gherkin
Scenario: Process single MP3 file
  Given an MP3 file without ReplayGain tags with current loudness of -12 LUFS
  When I run "loudness-normalizer music/track.mp3"
  Then the file should have REPLAYGAIN_TRACK_GAIN and REPLAYGAIN_TRACK_PEAK tags
  And GAIN tag value should be "-8.00 dB"
  And the terminal should show success message
```

### AC-3: Batch Process Directory
```gherkin
Scenario: Batch process directory
  Given a directory containing multiple FLAC and MP3 files
  When I run "loudness-normalizer /path/to/music"
  Then all FLAC and MP3 files should be recursively scanned
  And each file should be properly tagged
  And a progress bar should be displayed
  And a final summary should be shown
```

### AC-4: Skip Already Tagged Files
```gherkin
Scenario: Skip already tagged files (default behavior)
  Given a FLAC file with existing R128_TRACK_GAIN tag
  When I run "loudness-normalizer music/track.flac"
  Then the file should be skipped
  And "skipped" status should be displayed
  And the original tag should remain unchanged
```

### AC-5: Force Re-process Tagged Files
```gherkin
Scenario: Force re-process tagged files
  Given a FLAC file with existing R128_TRACK_GAIN tag
  When I run "loudness-normalizer --force music/track.flac"
  Then the file should be re-measured
  And the tags should be overwritten with new values
  And "updated" status should be displayed
```

### AC-6: Verbose Output Mode
```gherkin
Scenario: Verbose output mode
  Given two audio files in a directory
  When I run "loudness-normalizer --verbose /path/to/music"
  Then before/after LUFS values should be shown for each file
  And gain values (dB) should be displayed
  And processing status for each file should be shown
```

### AC-7: Generate Processing Report
```gherkin
Scenario: Generate processing report
  Given multiple audio files in a directory
  When I run "loudness-normalizer --report report.json /path/to/music"
  Then a JSON report file named "report.json" should be created
  And the report should include file paths
  And the report should include original LUFS values
  And the report should include gain values
  And the report should include processing status
```

### AC-8: Custom Target LUFS
```gherkin
Scenario: Custom target LUFS
  Given a FLAC file with current loudness of -14 LUFS
  When I run "loudness-normalizer --target -16 music/track.flac"
  Then the file should be tagged for -16 LUFS target
  And R128_TRACK_GAIN should be -512 (corresponding to -2 dB gain)
```

### AC-9: Handle Corrupted Audio File
```gherkin
Scenario: Handle corrupted audio file
  Given a corrupted FLAC file in a directory with valid files
  When I run "loudness-normalizer /path/to/music"
  Then an error message for the corrupted file should be displayed
  And the corrupted file should be skipped
  And other valid files should continue processing
  And the program should not crash
  And the error should be included in the report if generated
```

### AC-10: Display Help
```gherkin
Scenario: Display help
  When I run "loudness-normalizer --help"
  Then usage information should be displayed
  And all available options should be listed
  And descriptions for each option should be included
```

### AC-11: Display Version
```gherkin
Scenario: Display version
  When I run "loudness-normalizer --version"
  Then the version number should be displayed
```

### AC-12: Handle Unsupported Format
```gherkin
Scenario: Handle unsupported format
  Given a directory containing WAV and OGG files
  When I run "loudness-normalizer /path/to/music"
  Then the unsupported files should be skipped silently
  And no error should be raised
```

## Out of Scope (Future Enhancements)

The following features are explicitly out of scope for version 1.0.0:

- **Album Gain**: Calculate and tag album-level gain values
- **Additional Formats**: Support for WAV, OGG, AAC, M4A formats
- **True Peak**: Calculate and tag true peak values
- **Dry Run Mode**: Preview changes without modifying files
- **Parallel Processing**: Multi-threaded processing for large libraries
- **GUI Interface**: Graphical user interface
- **Configuration File**: YAML/TOML configuration file support
- **Library Database**: Track processed files in a database
- **Undo/Restore**: Remove or restore original tags

## Change Log

| Date       | Version | Description       | Author           |
|------------|---------|-------------------|------------------|
| 2026-02-16 | 1.0.3   | Mark as Realized - implementation complete, all 124 tests passing | Spec-Write Agent |
| 2026-02-16 | 1.0.2   | Activate spec for implementation (Draft → Active) | Spec-Write Agent |
| 2026-02-16 | 1.0.1   | Update Python requirement to 3.10+ (pytest 9.x compatibility); Add FFmpeg 4.0+ version requirement; Add pyloudnorm academic paper reference | Spec-Write Agent |
| 2026-02-16 | 1.0.0   | Initial draft     | Spec-Write Agent |

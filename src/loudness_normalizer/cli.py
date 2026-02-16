"""Command-line interface for loudness-normalizer.

This module provides the CLI entry point and argument parsing
for the loudness-normalizer tool.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .processor import process_batch
from .report import generate_report
from .scanner import scan_files


def create_parser() -> argparse.ArgumentParser:
    """Create the argument parser for the CLI.

    Returns:
        Configured ArgumentParser instance.
    """
    parser = argparse.ArgumentParser(
        prog="loudness-normalizer",
        description="Tag FLAC and MP3 files with loudness normalization metadata.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  loudness-normalizer music.flac          Process single file
  loudness-normalizer /music/album        Process directory
  loudness-normalizer --target -16 music/ Use custom target LUFS
  loudness-normalizer --force music.flac  Re-tag existing files
  loudness-normalizer --report out.json . Generate JSON report
""",
    )

    parser.add_argument(
        "paths",
        nargs="+",
        metavar="path",
        help="Path to file or directory to process",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    parser.add_argument(
        "--target",
        type=float,
        default=-20.0,
        metavar="TARGET",
        help="Target LUFS (default: -20)",
    )

    parser.add_argument(
        "--force",
        action="store_true",
        help="Recalculate and overwrite existing tags",
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show detailed per-file information",
    )

    parser.add_argument(
        "--report",
        type=str,
        metavar="REPORT",
        help="Generate JSON report to specified file",
    )

    return parser


def parse_args(args: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments.

    Args:
        args: Arguments to parse. If None, uses sys.argv.

    Returns:
        Parsed arguments namespace.
    """
    parser = create_parser()
    return parser.parse_args(args)


def main(argv: Sequence[str] | None = None) -> int:
    """Main entry point for the CLI.

    Args:
        argv: Command-line arguments. If None, uses sys.argv[1:].

    Returns:
        Exit code (0 for success, non-zero for error).
    """
    args = parse_args(argv)

    # Convert paths to Path objects
    paths = [Path(p) for p in args.paths]

    # Scan for audio files
    files = scan_files(paths)

    if not files:
        print("No audio files found.", file=sys.stderr)
        return 0

    # Process files
    results = process_batch(
        filepaths=files,
        target_lufs=args.target,
        force=args.force,
        verbose=args.verbose,
    )

    # Generate report if requested
    if args.report:
        generate_report(results, Path(args.report))
        if not args.verbose:
            print(f"Report saved to: {args.report}")

    # Print summary
    _print_summary(results)

    return 0


def _print_summary(results: list[dict]) -> None:
    """Print a summary of processing results.

    Args:
        results: List of result dictionaries.
    """
    total = len(results)
    success = sum(1 for r in results if r["status"] == "success")
    skipped = sum(1 for r in results if r["status"] == "skipped")
    errors = sum(1 for r in results if r["status"] == "error")

    print()
    print("=" * 50)
    print(f"Summary: {total} files processed")
    print(f"  Success: {success}")
    print(f"  Skipped: {skipped}")
    print(f"  Errors:  {errors}")
    print("=" * 50)


if __name__ == "__main__":
    sys.exit(main())

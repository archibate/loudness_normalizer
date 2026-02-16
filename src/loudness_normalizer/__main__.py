"""Entry point for running loudness-normalizer as a module."""

from loudness_normalizer.cli import main

if __name__ == "__main__":
    import sys

    sys.exit(main())

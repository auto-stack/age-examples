"""CLI entry point for `python -m tools.rally --emit-scene`."""

from __future__ import annotations

import argparse
from pathlib import Path

from .emit import emit_rally_scene


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--emit-scene", action="store_true")
    args = parser.parse_args()
    if args.emit_scene:
        emit_rally_scene(Path(__file__).resolve().parents[2])
        print("Emitted multi-stage Rally scene files and 3D assets successfully.")


if __name__ == "__main__":
    main()

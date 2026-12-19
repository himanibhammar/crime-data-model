"""CLI entry point for validating Crime Scene Graph annotation CSV files."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

from crime_scene_graph.validation import validate_dataset_files
from crime_scene_graph.vocabulary import get_profile


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate Crime Scene Graph object, relationship, and temporal action CSVs."
    )
    parser.add_argument("--objects", type=Path, help="Path to objects CSV.")
    parser.add_argument("--relationships", type=Path, help="Path to relationships CSV.")
    parser.add_argument("--actions", type=Path, help="Path to temporal actions CSV.")
    parser.add_argument(
        "--profile",
        default="generic",
        help="Vocabulary profile name ('generic' or 'pilot_v1'). Default: generic.",
    )
    parser.add_argument(
        "--video-id",
        default="Assault018_x264.mp4",
        help="Default video_id when CSV rows omit video_id/source_video.",
    )
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not any([args.objects, args.relationships, args.actions]):
        parser.error("Provide at least one of --objects, --relationships, or --actions.")

    profile = get_profile(args.profile)
    result = validate_dataset_files(
        objects_csv=args.objects,
        relationships_csv=args.relationships,
        temporal_actions_csv=args.actions,
        profile=profile,
        default_video_id=args.video_id,
    )
    print(result.summary())
    return 0 if result.is_valid else 1


if __name__ == "__main__":
    sys.exit(main())

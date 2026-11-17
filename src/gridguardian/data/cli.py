"""
Command-line interface for GridGuardian data ingestion and cleaning.
"""

import argparse
import json
from pathlib import Path

from gridguardian.data.pilot import run_pilot_pipeline, generate_pilot_raw_data


def main():
    parser = argparse.ArgumentParser(
        description="GridGuardian Data Pipeline CLI — Ingest and clean outages and weather data."
    )
    parser.add_argument(
        "--pilot",
        action="store_true",
        help="Run pilot pipeline for the 10 candidate Texas Gulf Coast counties.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Verify access and manifests without writing processed files.",
    )
    parser.add_argument(
        "--generate-raw",
        action="store_true",
        help="Force regeneration of raw pilot benchmark CSV files.",
    )

    args = parser.parse_args()
    base_dir = Path(__file__).resolve().parent.parent.parent.parent

    if args.generate_raw:
        raw_dir = base_dir / "data" / "raw"
        print(f"Generating pilot raw data in {raw_dir}...")
        out_outages, out_weather = generate_pilot_raw_data(raw_dir)
        print(f"Created: {out_outages.name} and {out_weather.name}")

    if args.pilot or not args.generate_raw:
        print(f"Running GridGuardian pilot data pipeline (dry_run={args.dry_run})...")
        summary = run_pilot_pipeline(base_dir, dry_run=args.dry_run)
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

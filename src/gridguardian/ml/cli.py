"""
Command-line interface for GridGuardian ML training, calibration, and evaluation.
"""

import argparse
import json
from pathlib import Path

from gridguardian.ml.trainer import ExperimentRunner


def main():
    parser = argparse.ArgumentParser(
        description="GridGuardian ML Training CLI — Train, calibrate, and evaluate XGBoost models."
    )
    parser.add_argument(
        "--train",
        action="store_true",
        help="Run full model training, calibration, ablations, and evaluation benchmark.",
    )

    args = parser.parse_args()
    base_dir = Path(__file__).resolve().parent.parent.parent.parent
    processed_dir = base_dir / "data" / "processed"
    artifacts_dir = base_dir / "artifacts"

    runner = ExperimentRunner(processed_dir, artifacts_dir)
    print("Running GridGuardian ML experiment benchmark...")
    summary = runner.run_all_experiments()
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

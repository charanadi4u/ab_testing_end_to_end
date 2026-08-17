"""Single command for the complete A/B-testing workflow."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ab_testing.pipeline import run_pipeline
from scripts.common import DEFAULT_CONFIG, DEFAULT_DATA, DEFAULT_OUTPUT


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = run_pipeline(args.config, args.data, args.output)
    decision = result.get("decision", {})
    if isinstance(decision, dict):
        print(f"Decision: {decision.get('decision')}")
        print(f"Reason: {decision.get('reason')}")
    print(f"Decision memo: {args.output / 'decision_memo.md'}")


if __name__ == "__main__":
    main()

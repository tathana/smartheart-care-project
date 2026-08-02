"""Generate the local-only Round 6 machine-readable E2E contract report."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
TESTS_ROOT = BACKEND_ROOT / "tests"
DEFAULT_OUTPUT = TESTS_ROOT / "baselines" / "ai_round6_e2e_contract.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    sys.path.insert(0, str(BACKEND_ROOT))
    sys.path.insert(0, str(TESTS_ROOT))
    from e2e_contract_harness import run_e2e_contract

    result = run_e2e_contract()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

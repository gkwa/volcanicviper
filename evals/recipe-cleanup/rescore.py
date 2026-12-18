# /// script
# requires-python = ">=3.11"
# ///
"""Score saved scratch vaults again, without spending any tokens."""

import argparse
import json
import pathlib
import sys

import score

HERE = pathlib.Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", default="case.json", help="case file to score by")
    parser.add_argument("run_dirs", type=pathlib.Path, nargs="+")
    args = parser.parse_args()

    case = json.loads((HERE / args.case).read_text())
    for run_dir in args.run_dirs:
        for vault in sorted(run_dir.glob("run*/vault")):
            result = score.score(vault, case)
            if result["passed"]:
                continue
            print(
                f"{run_dir.name} {vault.parent.name}: "
                f"unresolved={result['unresolved']} missing={result['missing']}"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())

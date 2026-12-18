# /// script
# requires-python = ">=3.11"
# ///
"""Run the recipe-cleanup skill on a fixed recipe post and score each run."""

import argparse
import concurrent.futures
import csv
import datetime
import json
import pathlib
import subprocess
import sys

import check_links
import scratch

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results.csv"
SKILL = pathlib.Path.home() / ".claude" / "skills" / "recipe-cleanup" / "SKILL.md"
FIELDS = [
    "timestamp",
    "model",
    "skill_hash",
    "run",
    "recipe_notes",
    "unresolved",
    "passed",
]


def recipe_notes(vault: pathlib.Path) -> list[pathlib.Path]:
    """Notes tagged recipe that were not in the baseline commit."""
    baseline = subprocess.run(
        ["git", "-C", str(vault), "rev-list", "--max-parents=0", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    subprocess.run(["git", "-C", str(vault), "add", "--all"], check=True)
    added = subprocess.run(
        ["git", "-C", str(vault), "diff", "--cached", "--name-only", "-z",
         "--diff-filter=A", baseline],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split("\0")
    paths = [vault / name for name in added if name.endswith(".md")]
    return [path for path in paths if "- recipe\n" in path.read_text()]


def model_used(transcript: pathlib.Path) -> str:
    for line in transcript.read_text().splitlines():
        event = json.loads(line)
        if event.get("subtype") == "init":
            return event.get("model", "")
    return ""


def trial(
    number: int, run_dir: pathlib.Path, case: dict, model: str | None
) -> dict[str, str | int]:
    vault = run_dir / f"run{number}" / "vault"
    scratch.build(vault, case["vault_commit"])
    prompt = (
        f"The Obsidian vault for this session is {vault}. "
        f"Wherever instructions name {scratch.REAL_VAULT}, use that path instead. "
        "Nobody can answer questions, so decide yourself.\n\n"
        f"{case['prompt']}"
    )
    scratch.ask(vault, prompt, model)

    notes = recipe_notes(vault)
    names = check_links.note_names(vault)
    unresolved = sorted(
        {link for note in notes for link in check_links.unresolved_links(note, names)}
    )
    skill_hash = subprocess.run(
        ["git", "hash-object", str(SKILL)], check=True, capture_output=True, text=True
    ).stdout[:8]
    passed = len(notes) >= case["expected_recipe_notes"] and not unresolved
    return {
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        "model": model_used(vault.parent / "transcript.jsonl"),
        "skill_hash": skill_hash,
        "run": number,
        "recipe_notes": len(notes),
        "unresolved": ";".join(unresolved),
        "passed": int(passed),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--model", help="for example sonnet, opus or haiku")
    args = parser.parse_args()

    case = json.loads((HERE / "case.json").read_text())
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = scratch.RUNS / f"{stamp}-{args.model or 'default'}"
    with concurrent.futures.ThreadPoolExecutor() as pool:
        rows = list(
            pool.map(
                lambda number: trial(number, run_dir, case, args.model),
                range(1, args.repeat + 1),
            )
        )

    is_new = not RESULTS.exists()
    with RESULTS.open("a", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        if is_new:
            writer.writeheader()
        writer.writerows(rows)

    passes = sum(int(row["passed"]) for row in rows)
    print(f"passed {passes}/{len(rows)}, scratch vaults in {run_dir}")
    return 0 if passes == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())

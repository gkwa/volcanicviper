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
RESULTS = HERE / "results-matched.csv"
PARALLEL = 4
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
    scratch.copy_memory(vault)
    prompt = (
        f"The Obsidian vault for this session is {vault}. "
        f"Wherever instructions name {scratch.REAL_VAULT}, use that path instead. "
        "Fetch web pages through a web-fetch subagent.\n\n"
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


def append(row: dict[str, str | int]) -> None:
    is_new = not RESULTS.exists()
    with RESULTS.open("a", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        if is_new:
            writer.writeheader()
        writer.writerow(row)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--model", help="for example sonnet, opus or haiku")
    args = parser.parse_args()

    case = json.loads((HERE / "case.json").read_text())
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = scratch.RUNS / f"{stamp}-{args.model or 'default'}"
    rows = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=PARALLEL) as pool:
        futures = [
            pool.submit(trial, number, run_dir, case, args.model)
            for number in range(1, args.repeat + 1)
        ]
        # save each row as it lands, so one crashed trial cannot lose the others
        for future in concurrent.futures.as_completed(futures):
            if future.exception():
                print(f"trial crashed: {future.exception()}", file=sys.stderr)
                continue
            append(future.result())
            rows.append(future.result())

    passes = sum(int(row["passed"]) for row in rows)
    print(f"passed {passes}/{len(rows)}, scratch vaults in {run_dir}")
    return 0 if passes == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())

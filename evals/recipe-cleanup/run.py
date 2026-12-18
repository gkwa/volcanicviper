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
import shutil
import subprocess
import sys

import check_links
import metrics
import scratch

HERE = pathlib.Path(__file__).resolve().parent
PARALLEL = 4
SKILLS = pathlib.Path.home() / ".claude" / "skills"
FIELDS = [
    "timestamp",
    "model",
    "skill_hash",
    "run",
    "recipe_notes",
    "unresolved",
    "passed",
    "resolver_hash",
    "resolver_ran",
    "total_tokens",
    "cost_usd",
]


def skill_hash(name: str) -> str:
    return subprocess.run(
        ["git", "hash-object", str(SKILLS / name / "SKILL.md")],
        check=True,
        capture_output=True,
        text=True,
    ).stdout[:8]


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


def trial(
    number: int, run_dir: pathlib.Path, case: dict, model: str | None
) -> dict[str, str | int]:
    vault = run_dir / f"run{number}" / "vault"
    scratch.build(vault, case["vault_commit"])
    scratch.copy_memory(vault)
    fixture = vault.parent / "recipe.txt"
    if "fixture" in case:
        shutil.copy(HERE / case["fixture"], fixture)
    prompt = (
        f"The Obsidian vault for this session is {vault}. "
        f"Wherever instructions name {scratch.REAL_VAULT}, use that path instead. "
        f"{case['instructions'].replace('{fixture}', str(fixture))}\n\n"
        f"{case['prompt']}"
    )
    scratch.ask(vault, prompt, model)

    notes = recipe_notes(vault)
    names = check_links.note_names(vault)
    unresolved = sorted(
        {link for note in notes for link in check_links.unresolved_links(note, names)}
    )
    passed = len(notes) >= case["expected_recipe_notes"] and not unresolved
    return {
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        "skill_hash": skill_hash("recipe-cleanup"),
        "run": number,
        "recipe_notes": len(notes),
        "unresolved": ";".join(unresolved),
        "passed": int(passed),
        "resolver_hash": skill_hash(metrics.RESOLVER),
        **metrics.read(vault.parent / "transcript.jsonl"),
    }


def append(results: pathlib.Path, row: dict[str, str | int]) -> None:
    is_new = not results.exists()
    with results.open("a", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        if is_new:
            writer.writeheader()
        writer.writerow(row)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", default="case.json", help="case file to run")
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--parallel", type=int, default=PARALLEL)
    parser.add_argument("--model", help="for example sonnet, opus or haiku")
    args = parser.parse_args()

    case = json.loads((HERE / args.case).read_text())
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = scratch.RUNS / f"{stamp}-{args.model or 'default'}-{pathlib.Path(args.case).stem}"
    rows = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.parallel) as pool:
        futures = [
            pool.submit(trial, number, run_dir, case, args.model)
            for number in range(1, args.repeat + 1)
        ]
        # save each row as it lands, so one crashed trial cannot lose the others
        for future in concurrent.futures.as_completed(futures):
            if future.exception():
                print(f"trial crashed: {future.exception()}", file=sys.stderr)
                continue
            append(HERE / case["results"], future.result())
            rows.append(future.result())

    passes = sum(int(row["passed"]) for row in rows)
    print(f"passed {passes}/{len(rows)}, scratch vaults in {run_dir}")
    return 0 if passes == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())

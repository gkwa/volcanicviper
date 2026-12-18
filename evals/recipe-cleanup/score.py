"""Decide whether the recipe notes a trial wrote are good enough."""

import pathlib
import subprocess

import check_links


def git(vault: pathlib.Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(vault), *args], check=True, capture_output=True, text=True
    ).stdout


def recipe_notes(vault: pathlib.Path) -> list[pathlib.Path]:
    """Notes tagged recipe that were not in the baseline commit."""
    baseline = git(vault, "rev-list", "--max-parents=0", "HEAD").strip()
    git(vault, "add", "--all")
    added = git(
        vault, "diff", "--cached", "--name-only", "-z", "--diff-filter=A", baseline
    ).split("\0")
    paths = [vault / name for name in added if name.endswith(".md")]
    return [path for path in paths if "- recipe\n" in path.read_text()]


def score(vault: pathlib.Path, case: dict) -> dict[str, str | int]:
    notes = recipe_notes(vault)
    names = check_links.note_names(vault)
    unresolved = sorted(
        {link for note in notes for link in check_links.unresolved_links(note, names)}
    )
    # an ingredient written without a wikilink leaves nothing unresolved to find
    linked = {link for note in notes for link in check_links.links(note)}
    missing = sorted(
        link
        for link in case["required_links"]
        if check_links.normalize(link) not in linked
    )
    enough = len(notes) >= case["expected_recipe_notes"]
    return {
        "recipe_notes": len(notes),
        "unresolved": ";".join(unresolved),
        "passed": int(enough and not unresolved and not missing),
        "missing": ";".join(missing),
    }

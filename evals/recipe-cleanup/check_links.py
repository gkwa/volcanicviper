# /// script
# requires-python = ">=3.11"
# ///
"""Report wikilinks in the given notes that point at no note in the vault."""

import argparse
import pathlib
import re
import sys
import unicodedata

WIKILINK = re.compile(r"\[\[([^\]|#]*)[^\]]*\]\]")


def normalize(name: str) -> str:
    return unicodedata.normalize("NFC", name).strip().lower()


def note_names(vault: pathlib.Path) -> set[str]:
    return {normalize(path.stem) for path in vault.rglob("*.md")}


def links(note: pathlib.Path) -> set[str]:
    return {normalize(target) for target in WIKILINK.findall(note.read_text())}


def unresolved_links(note: pathlib.Path, names: set[str]) -> list[str]:
    targets = WIKILINK.findall(note.read_text())
    # an empty target is a link to a heading in the same note
    return sorted(
        {
            target
            for target in targets
            if target and normalize(target.split("/")[-1]) not in names
        }
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", type=pathlib.Path, required=True)
    parser.add_argument("notes", type=pathlib.Path, nargs="+")
    args = parser.parse_args()

    names = note_names(args.vault)
    failures = 0
    for note in args.notes:
        for target in unresolved_links(note, names):
            print(f"{note.name}: [[{target}]]", file=sys.stderr)
            failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

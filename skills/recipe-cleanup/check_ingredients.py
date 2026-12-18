# /// script
# requires-python = ">=3.11"
# ///
"""Report ingredient lines and wikilinks a cleaned recipe note still gets wrong."""

import argparse
import pathlib
import re
import sys
import unicodedata

WIKILINK = re.compile(r"\[\[([^\]|#]*)[^\]]*\]\]")


def normalize(name: str) -> str:
    return unicodedata.normalize("NFC", name).strip().lower()


def problems(note: pathlib.Path, names: set[str]) -> list[str]:
    found = []
    for line in note.read_text().splitlines():
        for target in WIKILINK.findall(line):
            # an empty target is a link to a heading in the same note
            if target and normalize(target.split("/")[-1]) not in names:
                found.append(f"no note for [[{target}]]")
        if not line.startswith("- [x]"):
            continue
        if "](http" in line:
            found.append(f"web link instead of a wikilink: {line}")
        elif "[[" not in line:
            found.append(f"ingredient without a wikilink: {line}")
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", type=pathlib.Path, required=True)
    parser.add_argument("notes", type=pathlib.Path, nargs="+")
    args = parser.parse_args()

    names = {normalize(path.stem) for path in args.vault.rglob("*.md")}
    failed = False
    for note in args.notes:
        for problem in problems(note, names):
            print(f"{note.name}: {problem}", file=sys.stderr)
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

# /// script
# requires-python = ">=3.11"
# ///
"""Save the soup recipe text the cut-down case reads, outside git."""

import html
import json
import pathlib
import re
import sys
import urllib.request

API = "https://emilyrnunn.substack.com/api/v1/posts/a-man-friendly-white-bean-and-mozzarella"
FIXTURE = pathlib.Path(__file__).resolve().parent / "fixtures" / "soup.txt"
START = "*RECIPE: Creamy Cauliflower"
END = "FROM THE ARCHIVE"


def main() -> int:
    request = urllib.request.Request(API, headers={"User-Agent": "recipe-eval"})
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)["body_html"]
    body = re.sub(r'<img[^>]*?src="([^"]+)"[^>]*>', r" [image \1] ", body)
    body = re.sub(r"</(p|li|h\d|div)>", "\n", body)
    text = html.unescape(re.sub(r"<[^>]+>", "", body))
    if START not in text or END not in text:
        print("the post no longer has the expected recipe markers", file=sys.stderr)
        return 1
    recipe = text[text.index(START) : text.index(END)]
    FIXTURE.parent.mkdir(exist_ok=True)
    FIXTURE.write_text(f"by Emily Nunn, The Department of Salad\n\n{recipe.strip()}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

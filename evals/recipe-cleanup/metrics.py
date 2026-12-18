"""Read what one trial did and used from its transcript."""

import json
import pathlib

RESOLVER = "resolve-recipe-ingredient-link"
TOKEN_KEYS = [
    "inputTokens",
    "cacheCreationInputTokens",
    "cacheReadInputTokens",
    "outputTokens",
]


def read(transcript: pathlib.Path) -> dict[str, str | int]:
    found: dict[str, str | int] = {
        "model": "",
        "resolver_ran": 0,
        "total_tokens": 0,
        "cost_usd": "",
    }
    for line in transcript.read_text().splitlines():
        event = json.loads(line)
        if event.get("subtype") == "init":
            found["model"] = event.get("model", "")
        if f'"skill":"{RESOLVER}"' in line:
            found["resolver_ran"] = 1
        if event.get("type") != "result":
            continue
        found["cost_usd"] = f"{event.get('total_cost_usd', 0):.2f}"
        found["total_tokens"] = sum(
            usage.get(key, 0)
            for usage in event.get("modelUsage", {}).values()
            for key in TOKEN_KEYS
        )
    return found

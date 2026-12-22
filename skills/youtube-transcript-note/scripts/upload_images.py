"""Upload images to Imgur and print one "path link" line per image."""

import json
import subprocess
import sys
import time

GAP_SECONDS = 5


def read_client_id() -> str:
    return subprocess.run(
        ["security", "find-generic-password", "-s", "imgur-api", "-w"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def upload(path: str, client_id: str) -> str:
    result = subprocess.run(
        [
            "curl",
            "--silent",
            "--header",
            f"Authorization: Client-ID {client_id}",
            "--form",
            f"image=@{path}",
            "https://api.imgur.com/3/image",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    try:
        return json.loads(result.stdout)["data"]["link"]
    except (json.JSONDecodeError, KeyError):
        sys.exit(f"upload failed for {path}: {result.stdout[:200]}")


def main() -> None:
    client_id = read_client_id()
    for index, path in enumerate(sys.argv[1:]):
        if index:
            time.sleep(GAP_SECONDS)
        print(f"{path} {upload(path, client_id)}", flush=True)


if __name__ == "__main__":
    main()

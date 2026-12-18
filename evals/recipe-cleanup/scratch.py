"""Build a throwaway vault and run Claude in it, walled off from the real one."""

import io
import pathlib
import re
import shutil
import subprocess
import tarfile

HOME = pathlib.Path.home()
REAL_VAULT = HOME / "Documents" / "Obsidian Vault"
RUNS = HOME / ".cache" / "recipe-cleanup-eval"
TIMEOUT_SECONDS = 1800


def memory_dir(folder: pathlib.Path) -> pathlib.Path:
    """Where Claude Code keeps auto-memory for sessions started in folder."""
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(folder))
    return HOME / ".claude" / "projects" / slug / "memory"


def copy_memory(vault: pathlib.Path) -> None:
    """Give a trial the same memory the failed session had."""
    shutil.copytree(memory_dir(REAL_VAULT), memory_dir(vault))


def build(vault: pathlib.Path, commit: str) -> None:
    """Fill vault with the markdown notes as they were at commit."""
    archive = subprocess.run(
        ["git", "-C", str(REAL_VAULT), "archive", commit, "--", ":(glob)**/*.md"],
        check=True,
        capture_output=True,
    ).stdout
    vault.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(vault)
    for command in (["init"], ["add", "--all"], ["commit", "--message=baseline"]):
        subprocess.run(
            ["git", "-C", str(vault), *command], check=True, capture_output=True
        )


def sandbox_profile(vault: pathlib.Path) -> str:
    """Deny the real vault entirely, and writes outside the scratch run."""
    writable = [
        vault.parent,
        HOME / ".claude",
        HOME / ".cache",
        HOME / "Library" / "Caches",
        HOME / "Library" / "Keychains",
        pathlib.Path("/private/tmp"),
        pathlib.Path("/private/var/folders"),
        pathlib.Path("/dev"),
    ]
    allowed = " ".join(f'(subpath "{path}")' for path in writable)
    return (
        "(version 1)(allow default)"
        "(deny file-write*)"
        f'(allow file-write* {allowed} (regex #"^{HOME}/\\.claude\\.json"))'
        f'(deny file-read* file-write* (subpath "{REAL_VAULT}"))'
        f'(deny file-write* (subpath "{memory_dir(REAL_VAULT)}"))'
    )


def ask(vault: pathlib.Path, prompt: str, model: str | None) -> None:
    """Run one headless Claude session, saving its transcript beside the vault."""
    command = [
        "sandbox-exec",
        "-p",
        sandbox_profile(vault),
        "claude",
        "--print",
        "--output-format=stream-json",
        "--verbose",
        "--strict-mcp-config",
        "--no-chrome",
        "--permission-mode=acceptEdits",
        "--allowedTools=Bash,Read,Write,Edit,Glob,Grep,Skill,Agent,WebFetch",
        "--disallowedTools=Bash(git push:*)",
    ]
    if model:
        command.append(f"--model={model}")
    with (vault.parent / "transcript.jsonl").open("w") as transcript:
        subprocess.run(
            command,
            cwd=vault,
            input=prompt,
            text=True,
            stdout=transcript,
            check=True,
            timeout=TIMEOUT_SECONDS,
        )

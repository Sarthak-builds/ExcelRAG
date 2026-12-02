"""PreToolUse hook (Bash): block dangerous shell and git commands.

Adapted from mattpocock-skills `git-guardrails-claude-code`. Difference: a normal
`git push` of a feature branch is allowed (our workflow pushes phase branches and
opens PRs); force-push and any push to main/master are blocked.
Exit code 2 = block; stderr is shown to Claude.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys

BLOCKED: list[tuple[str, str]] = [
    (r"\bgit\s+push\b.*(\s--force\b|\s--force-with-lease\b|\s-f\b|\s\+\S)", "force-push"),
    (r"\bgit\s+push\b.*(\s|:)(main|master)\b", "push to main/master"),
    (r"\bgit\s+reset\s+--hard\b", "git reset --hard"),
    (r"\bgit\s+clean\s+-\w*f", "git clean -f"),
    (r"\bgit\s+branch\s+-D\b", "git branch -D"),
    (r"\bgit\s+(checkout|restore)\s+(--\s+)?\.(\s|$)", "discard all working changes"),
    (r"--no-verify\b", "skipping git hooks"),
    (r"\brm\s+(-\w*r\w*f\w*|-\w*f\w*r\w*|-r\s+-f|-f\s+-r)\b", "rm -rf"),
    (r"\b(curl|wget|iwr|Invoke-WebRequest)\b[^|]*\|\s*(ba|z)?sh\b", "pipe download to shell"),
    (r"\b(curl|wget|iwr|Invoke-WebRequest)\b[^|]*\|\s*(iex|Invoke-Expression)\b", "pipe download to shell"),
    (r"\bcat\s+\S*\.env\b|\btype\s+\S*\.env\b", "reading .env"),
]


def current_branch() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, timeout=5, check=False,
        )
        return out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    command: str = (payload.get("tool_input") or {}).get("command", "") or ""

    for pattern, label in BLOCKED:
        if re.search(pattern, command):
            print(f"BLOCKED ({label}): '{command}'. Ask the user to run it if it is really needed.", file=sys.stderr)
            return 2

    # `git push` without an explicit ref (remote + branch) while on main/master.
    for match in re.finditer(r"\bgit\s+push\b([^;&|]*)", command):
        positional = [t for t in match.group(1).split() if not t.startswith("-")]
        if len(positional) < 2 and current_branch() in {"main", "master"}:
            print("BLOCKED (push from main): work on a phase/NN-* branch and open a PR.", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

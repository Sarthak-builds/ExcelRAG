"""PreToolUse hook (Edit|Write|MultiEdit): stop the agent from weakening tests.

Blocks an edit to a test file when it
  - reduces the number of test functions, or
  - adds skip / xfail / only markers.
The user can still make such changes by hand.
Exit code 2 = block; stderr is shown to Claude.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

TEST_PATH = re.compile(
    r"(^|[\\/])tests?[\\/]|(^|[\\/])test_[^\\/]*\.py$|_test\.py$|\.(test|spec)\.[jt]sx?$"
)
PY_TEST_DEF = re.compile(r"^\s*(async\s+)?def\s+test_\w*", re.MULTILINE)
TS_TEST_DEF = re.compile(r"\b(it|test)(\.each\([^)]*\))?\s*\(")
PY_SKIP = re.compile(r"pytest\.mark\.(skip|skipif|xfail)|pytest\.(skip|xfail)\(|unittest\.skip")
TS_SKIP = re.compile(r"\b(it|test|describe)\.(skip|only|todo)\b|\bx(it|describe|test)\s*\(")


def counts(text: str, is_py: bool) -> tuple[int, int]:
    if is_py:
        return len(PY_TEST_DEF.findall(text)), len(PY_SKIP.findall(text))
    return len(TS_TEST_DEF.findall(text)), len(TS_SKIP.findall(text))


def old_new(tool: str, inp: dict) -> tuple[str, str]:
    if tool == "Edit":
        return inp.get("old_string", "") or "", inp.get("new_string", "") or ""
    if tool == "MultiEdit":
        edits = inp.get("edits") or []
        return (
            "\n".join(e.get("old_string", "") for e in edits),
            "\n".join(e.get("new_string", "") for e in edits),
        )
    if tool == "Write":
        path = Path(inp.get("file_path", ""))
        old = path.read_text(encoding="utf-8", errors="ignore") if path.is_file() else ""
        return old, inp.get("content", "") or ""
    return "", ""


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    tool = payload.get("tool_name", "")
    inp = payload.get("tool_input") or {}
    file_path = inp.get("file_path", "") or ""
    project = os.environ.get("CLAUDE_PROJECT_DIR")
    if project and not os.path.abspath(file_path).lower().startswith(os.path.abspath(project).lower()):
        return 0  # only guard files inside this project
    if not TEST_PATH.search(file_path.replace("\\", "/")):
        return 0

    is_py = file_path.endswith(".py")
    old, new = old_new(tool, inp)
    old_tests, old_skips = counts(old, is_py)
    new_tests, new_skips = counts(new, is_py)

    if new_tests < old_tests:
        print(
            f"BLOCKED: this edit removes {old_tests - new_tests} test(s) from {file_path}. "
            "Never delete tests to make them pass. Fix the code, or stop and ask the user.",
            file=sys.stderr,
        )
        return 2
    if new_skips > old_skips:
        print(
            f"BLOCKED: this edit adds a skip/xfail/only marker to {file_path}. "
            "Fix the code, or stop and ask the user.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

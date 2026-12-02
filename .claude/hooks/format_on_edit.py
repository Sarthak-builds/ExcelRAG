"""PostToolUse hook (Edit|Write|MultiEdit): format and lint the edited file.

Python → ruff format + ruff check --fix (via uv, in backend/).
TS/JS  → biome check --write (via frontend/node_modules).
No-op when the tool chain is not installed yet (before Phase 0 / Phase 8).
Exit code 2 = remaining lint errors are shown to Claude so it fixes them.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR", Path(__file__).resolve().parents[2]))
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=60, check=False)


def handle_python(path: Path) -> int:
    if not (BACKEND / "pyproject.toml").is_file() or shutil.which("uv") is None:
        return 0
    if BACKEND not in path.parents:
        return 0
    run(["uv", "run", "ruff", "format", str(path)], BACKEND)
    result = run(["uv", "run", "ruff", "check", "--fix", str(path)], BACKEND)
    if result.returncode != 0:
        print(f"ruff found problems in {path}:\n{result.stdout[-2000:]}", file=sys.stderr)
        return 2
    return 0


def handle_ts(path: Path) -> int:
    biome = FRONTEND / "node_modules" / ".bin" / ("biome.cmd" if os.name == "nt" else "biome")
    if not biome.exists() or FRONTEND not in path.parents:
        return 0
    result = run([str(biome), "check", "--write", str(path)], FRONTEND)
    if result.returncode != 0:
        print(f"biome found problems in {path}:\n{(result.stdout + result.stderr)[-2000:]}", file=sys.stderr)
        return 2
    return 0


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    file_path = (payload.get("tool_input") or {}).get("file_path", "")
    if not file_path:
        return 0
    path = Path(file_path).resolve()
    try:
        if path.suffix == ".py":
            return handle_python(path)
        if path.suffix in {".ts", ".tsx", ".js", ".jsx"}:
            return handle_ts(path)
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"format hook skipped: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

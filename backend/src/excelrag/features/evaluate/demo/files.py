import json
from pathlib import Path
from typing import Any

from excelrag.core.paths import REPO_ROOT

# Where the UI reads its recorded pipeline data. Plain files, so the demo needs no server.
DEMO_DIR = REPO_ROOT / "frontend" / "public" / "demo"
RAW_DIR = DEMO_DIR / "raw"


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2, default=str)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")

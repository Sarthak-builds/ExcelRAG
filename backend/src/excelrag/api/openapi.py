import json
from pathlib import Path
from typing import Any

from excelrag.api.main import create_app
from excelrag.core.config import Settings
from excelrag.core.paths import REPO_ROOT

# The API contract as a file. The frontend generates its types from it (CLAUDE.md §8: never write
# API types by hand). `make api-client` runs this and then the generator.
OPENAPI_FILE = REPO_ROOT / "frontend" / "openapi.json"


def build_schema() -> dict[str, Any]:
    # ENV=dev so the dev token route is part of the contract the demo UI uses.
    app = create_app(settings=Settings(env="dev", database_url="postgresql+psycopg://openapi/none"))
    return app.openapi()


def write(path: Path = OPENAPI_FILE) -> Path:
    text = json.dumps(build_schema(), indent=2) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


if __name__ == "__main__":
    write()

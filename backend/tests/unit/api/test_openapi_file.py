import json

from excelrag.api.openapi import OPENAPI_FILE, build_schema


def test_committed_openapi_file_matches_the_api() -> None:
    """The frontend types come from this file. If a route changes, run `make api-client`."""
    committed = json.loads(OPENAPI_FILE.read_text(encoding="utf-8"))
    assert committed == build_schema()

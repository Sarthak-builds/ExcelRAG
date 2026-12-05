import asyncio
import hashlib
import json
from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel

from excelrag.core.errors import ReplayMissError
from excelrag.llm.base import LLMClient, LLMResult, Message


def _key(model: str, messages: Sequence[Message], schema: type[BaseModel] | None) -> str:
    """A hash of everything the model sees. A changed prompt, schema or model is a new key,
    so a stale reply can never be used for it."""
    payload = {
        "model": model,
        "messages": [m.model_dump() for m in messages],
        "schema": schema.model_json_schema() if schema else None,
    }
    text = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class ReplayLLM:
    """Replays recorded replies (eval, CI: no API key, no cost). With `inner` it is live:
    it calls the real model for a prompt it has not seen, and records the reply."""

    def __init__(self, path: Path, model: str, inner: LLMClient | None = None) -> None:
        self._path = path
        self._model = model
        self._inner = inner
        self._lock = asyncio.Lock()
        self._replies: dict[str, LLMResult] = self._load()

    def _load(self) -> dict[str, LLMResult]:
        if not self._path.exists():
            return {}
        replies: dict[str, LLMResult] = {}
        for line in self._path.read_text(encoding="utf-8").splitlines():
            entry = json.loads(line)
            replies[entry["key"]] = LLMResult.model_validate(entry["result"])
        return replies

    async def complete(
        self, messages: Sequence[Message], schema: type[BaseModel] | None = None
    ) -> LLMResult:
        key = _key(self._model, messages, schema)
        if key in self._replies:
            return self._replies[key]
        if self._inner is None:
            raise ReplayMissError("no recorded reply for this prompt; run the eval with --live")
        result = await self._inner.complete(messages, schema)
        async with self._lock:
            self._replies[key] = result
            self._path.parent.mkdir(parents=True, exist_ok=True)
            entry = {"key": key, "result": result.model_dump(mode="json")}
            with self._path.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return result

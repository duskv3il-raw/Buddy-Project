import json
from pathlib import Path
from typing import List


class ContextStore:
    def __init__(self, storage_path: str | Path | None = None) -> None:
        self.storage_path = Path(storage_path or "context.json")
        self.chunks: List[str] = []
        self._load()
        if not self.storage_path.exists():
            self._save()

    def _load(self) -> None:
        if self.storage_path.exists():
            data = json.loads(self.storage_path.read_text(encoding="utf-8"))
            self.chunks = data.get("chunks", [])

    def _save(self) -> None:
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.storage_path.write_text(
            json.dumps({"chunks": self.chunks}, indent=2),
            encoding="utf-8",
        )

    def add_chunk(self, text: str) -> None:
        cleaned = text.strip()
        if cleaned:
            self.chunks.append(cleaned)
            self._save()

    def get_context_window(self, limit: int = 8) -> List[str]:
        return self.chunks[-limit:]

    def find_relevant_context(self, query: str) -> str:
        query_lower = query.lower()
        relevant = [chunk for chunk in self.chunks if query_lower in chunk.lower()]
        if relevant:
            return "\n".join(relevant[-3:])
        return "\n".join(self.chunks[-3:])

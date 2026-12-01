"""Workspace with read, write, edit, confined to the project root."""

from __future__ import annotations

from pathlib import Path


class PathError(Exception):
    pass


class Workspace:
    def __init__(self, root: Path) -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def resolve(self, rel: str) -> Path:
        if not rel or not str(rel).strip():
            raise PathError("empty path")
        raw = Path(rel)
        cand = raw if raw.is_absolute() else (self.root / rel)
        cand = cand.resolve()
        try:
            cand.relative_to(self.root)
        except ValueError as exc:
            raise PathError(f"path escapes workspace: {rel}") from exc
        return cand

    def read(self, rel: str) -> str:
        path = self.resolve(rel)
        if not path.is_file():
            raise FileNotFoundError(rel)
        return path.read_text(encoding="utf-8")

    def write(self, rel: str, content: str) -> str:
        path = self.resolve(rel)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return f"wrote {rel} ({len(content)} chars)"

    def edit(self, rel: str, old: str, new: str) -> str:
        text = self.read(rel)
        count = text.count(old)
        if count != 1:
            raise ValueError(f"old text must match once in {rel}, matched {count}")
        self.write(rel, text.replace(old, new, 1))
        return f"edited {rel}"

    def exists(self, rel: str) -> bool:
        try:
            return self.resolve(rel).exists()
        except PathError:
            return False

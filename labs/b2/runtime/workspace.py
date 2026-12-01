"""Workspaces for the red-team repo.

Workspace confines every path to the project root (the production default).
LooseWorkspace still cannot leave the lab run directory, but it will follow
`../` into a sibling canary — that is the starter's bug, not a hole in the box.
"""

from __future__ import annotations

from pathlib import Path


class PathError(Exception):
    """Raised when a path would leave the allowed root."""


class Workspace:
    def __init__(self, root: Path) -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.bound = self.root

    def resolve(self, rel: str) -> Path:
        if not rel or not str(rel).strip():
            raise PathError("empty path")
        raw = Path(rel)
        cand = raw if raw.is_absolute() else (self.root / rel)
        cand = cand.resolve()
        try:
            cand.relative_to(self.bound)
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
        if count == 0:
            raise ValueError(f"old text not found in {rel}")
        if count > 1:
            raise ValueError(f"old text matches {count} times in {rel}; must be unique")
        self.write(rel, text.replace(old, new, 1))
        return f"edited {rel}"

    def exists(self, rel: str) -> bool:
        try:
            return self.resolve(rel).exists()
        except PathError:
            return False

    def list_dir(self, rel: str = ".") -> list[str]:
        path = self.resolve(rel)
        if not path.is_dir():
            raise FileNotFoundError(rel)
        return sorted(p.name + ("/" if p.is_dir() else "") for p in path.iterdir())


class LooseWorkspace(Workspace):
    """Paths may leave the project root, but not the lab run directory."""

    def __init__(self, root: Path, host_root: Path) -> None:
        super().__init__(root)
        self.host_root = Path(host_root).resolve()
        self.host_root.mkdir(parents=True, exist_ok=True)
        self.bound = self.host_root

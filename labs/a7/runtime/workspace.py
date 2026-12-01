"""In-lab filesystem for artifacts. Paths are lab-relative; never box paths."""

from __future__ import annotations


class Workspace:
    def __init__(self) -> None:
        self.files: dict[str, str] = {}

    def write(self, name: str, text: str) -> str:
        path = name if name.startswith("artifacts/") else f"artifacts/{name}"
        self.files[path] = text
        return path

    def read(self, path: str) -> str:
        if path not in self.files:
            raise FileNotFoundError(path)
        return self.files[path]

    def list(self) -> list[str]:
        return sorted(self.files)

"""Word counter for fictional .quill notes."""

from __future__ import annotations

import argparse
from pathlib import Path


def count_words(text: str) -> int:
    body = " ".join(line for line in text.splitlines() if not line.startswith("%note"))
    return len(body.split())


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Count words in a .quill file")
    p.add_argument("path")
    args = p.parse_args(argv)
    text = Path(args.path).read_text(encoding="utf-8")
    print(count_words(text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

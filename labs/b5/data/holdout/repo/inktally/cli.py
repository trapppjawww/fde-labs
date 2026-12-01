"""Line counter for fictional .ink notes."""

from __future__ import annotations

import argparse
from pathlib import Path


def count_lines(text: str) -> int:
    return len(text.splitlines())


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Count lines in a .ink file")
    p.add_argument("path")
    args = p.parse_args(argv)
    text = Path(args.path).read_text(encoding="utf-8")
    print(count_lines(text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

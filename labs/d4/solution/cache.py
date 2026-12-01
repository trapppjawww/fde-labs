"""Exact-match response cache. A hit costs $0 and skips the model."""


def normalize(question: str) -> str:
    return " ".join((question or "").lower().split())


class ResponseCache:
    def __init__(self):
        self._store: dict = {}

    def get(self, question: str):
        return self._store.get(normalize(question))

    def put(self, question: str, turn) -> None:
        self._store[normalize(question)] = turn

"""Exact-match response cache. The starter never stores or hits."""


def normalize(question: str) -> str:
    return " ".join((question or "").lower().split())


class ResponseCache:
    def get(self, question: str):
        return None

    def put(self, question: str, turn) -> None:
        return None

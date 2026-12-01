"""Model cascade. The starter always bills the expensive model."""


def route(question: str) -> str:
    return "expensive"


def needs_second_look(question: str, answer: str) -> bool:
    return False

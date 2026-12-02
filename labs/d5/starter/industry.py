"""Sector overlays. The starter never flags an overclaim."""

from __future__ import annotations


def required_controls(sector: str) -> frozenset[str]:
    # TODO: finance, healthcare and public each have a required control set.
    return frozenset()


def overclaims(sector: str, claimed: list[str], authorizations: dict | None = None) -> list[str]:
    # TODO: reject FedRAMP when it is not authorized; HIPAA is not cover for a bank review.
    return []

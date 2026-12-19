from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SimEvent:
    day: int
    slot: str
    kind: str
    message: str
"""Campaign-unique, save/restore-safe deterministic bot ID generator."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class BotIdGenerator:
    """Generates strictly increasing campaign-wide IDs like `bot_12_000042`."""

    sequence: int = 0

    def next_id(self, turn: int) -> str:
        if turn < 0:
            raise ValueError("turn must be non-negative")
        self.sequence += 1
        return f"bot_{turn}_{self.sequence:06d}"

    def snapshot(self) -> dict[str, int]:
        return {"sequence": self.sequence}

    @classmethod
    def from_snapshot(cls, data: dict[str, int]) -> BotIdGenerator:
        return cls(sequence=int(data["sequence"]))

"""Immutable, counter-based, JSON-safe deterministic PRNG streams for Empire.

Every draw hashes `(seed_type, seed, stream_name, cursor)` with BLAKE2b
(length-prefixed framing to avoid delimiter and type collisions), advances only
that stream's cursor, and returns `(value, updated_streams)` without mutating
existing state.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from hashlib import blake2b
from typing import Any, TypeVar

T = TypeVar("T")

_U64_MOD = 1 << 64
_FLOAT_SCALE = 1.0 / (1 << 53)


def _encode_field(value: str) -> bytes:
    raw = value.encode("utf-8")
    return f"{len(raw)}:".encode("ascii") + raw


def _encode_seed(seed: str | int) -> bytes:
    seed_type = "int" if isinstance(seed, int) else "str"
    return _encode_field(seed_type) + _encode_field(str(seed))


def _blake2b_u64(seed: str | int, stream_name: str, cursor: int) -> int:
    payload = _encode_seed(seed) + _encode_field(stream_name) + _encode_field(str(cursor))
    digest = blake2b(payload, digest_size=8).digest()
    return int.from_bytes(digest, "big", signed=False)


def normalize_cursors(
    cursors: Iterable[tuple[str, int]] | Mapping[str, int],
) -> tuple[tuple[str, int], ...]:
    """Validate and sort `(stream_name, cursor)` pairs with no duplicates."""
    items: list[tuple[str, int]]
    if isinstance(cursors, Mapping):
        items = list(cursors.items())
    else:
        items = list(cursors)

    seen: set[str] = set()
    validated: list[tuple[str, int]] = []
    for name, cursor in items:
        if not isinstance(name, str) or not name:
            raise ValueError(f"Stream name must be a non-empty string, got {name!r}")
        if isinstance(cursor, bool) or not isinstance(cursor, int):
            raise TypeError(f"Cursor for stream {name!r} must be an int, got {cursor!r}")
        if cursor < 0:
            raise ValueError(f"Cursor for stream {name!r} must be non-negative, got {cursor}")
        if name in seen:
            raise ValueError(f"Duplicate stream name: {name!r}")
        seen.add(name)
        validated.append((name, cursor))

    validated.sort(key=lambda pair: pair[0])
    return tuple(validated)


@dataclass(frozen=True, slots=True)
class RandomStreams:
    """Immutable deterministic RNG state suitable for `WorldState` and JSON saves."""

    seed: str | int
    stream_cursors: tuple[tuple[str, int], ...] = ()

    def __post_init__(self) -> None:
        if isinstance(self.seed, bool) or not isinstance(self.seed, (str, int)):
            raise TypeError(f"Seed must be str or int, got {self.seed!r}")
        normalized = normalize_cursors(self.stream_cursors)
        object.__setattr__(self, "stream_cursors", normalized)

    def cursor(self, stream_name: str) -> int:
        """Return the current draw cursor for `stream_name` (0 if never drawn)."""
        if not isinstance(stream_name, str) or not stream_name:
            raise ValueError(f"Stream name must be a non-empty string, got {stream_name!r}")
        for name, value in self.stream_cursors:
            if name == stream_name:
                return value
        return 0

    def _with_cursor(self, stream_name: str, new_cursor: int) -> RandomStreams:
        updated: list[tuple[str, int]] = []
        found = False
        for name, value in self.stream_cursors:
            if name == stream_name:
                updated.append((name, new_cursor))
                found = True
            else:
                updated.append((name, value))
        if not found:
            updated.append((stream_name, new_cursor))
            updated.sort(key=lambda pair: pair[0])
        return RandomStreams(seed=self.seed, stream_cursors=tuple(updated))

    def next_u64(self, stream_name: str) -> tuple[int, RandomStreams]:
        """Return an unsigned 64-bit integer in `[0, 2**64)` and updated state."""
        cur = self.cursor(stream_name)
        value = _blake2b_u64(self.seed, stream_name, cur)
        return value, self._with_cursor(stream_name, cur + 1)

    def next_int(self, stream_name: str, upper_bound: int) -> tuple[int, RandomStreams]:
        """Return an unbiased uniform integer in `[0, upper_bound)` via rejection sampling."""
        if isinstance(upper_bound, bool) or not isinstance(upper_bound, int):
            raise TypeError(f"upper_bound must be an int, got {upper_bound!r}")
        if upper_bound <= 0:
            raise ValueError(f"upper_bound must be > 0, got {upper_bound}")
        if upper_bound > _U64_MOD:
            raise ValueError(f"upper_bound must be <= 2**64, got {upper_bound}")

        cur = self.cursor(stream_name)
        limit = (_U64_MOD // upper_bound) * upper_bound
        while True:
            raw = _blake2b_u64(self.seed, stream_name, cur)
            cur += 1
            if raw < limit:
                return raw % upper_bound, self._with_cursor(stream_name, cur)

    def next_range(self, stream_name: str, low: int, high: int) -> tuple[int, RandomStreams]:
        """Return an unbiased uniform integer in inclusive `[low, high]`."""
        if isinstance(low, bool) or isinstance(high, bool) or not isinstance(low, int) or not isinstance(high, int):
            raise TypeError("low and high must be ints")
        if high < low:
            raise ValueError(f"high ({high}) must be >= low ({low})")
        span = high - low + 1
        offset, next_streams = self.next_int(stream_name, span)
        return low + offset, next_streams

    def next_float(self, stream_name: str) -> tuple[float, RandomStreams]:
        """Return a uniform float in `[0.0, 1.0)` using 53 bits of precision."""
        raw, next_streams = self.next_u64(stream_name)
        value = (raw >> 11) * _FLOAT_SCALE
        return value, next_streams

    def choice(self, stream_name: str, options: Sequence[T]) -> tuple[T, RandomStreams]:
        """Choose one item uniformly from a non-empty sequence."""
        if not options:
            raise ValueError("options must be non-empty")
        idx, next_streams = self.next_int(stream_name, len(options))
        return options[idx], next_streams

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a JSON-friendly dictionary with sorted stream keys."""
        return {
            "seed": self.seed,
            "stream_cursors": [[name, cur] for name, cur in self.stream_cursors],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RandomStreams:
        """Deserialize from JSON data, normalizing stream ordering and invariants."""
        seed = data["seed"]
        raw_cursors = data.get("stream_cursors", ())
        if isinstance(raw_cursors, Mapping):
            return cls(seed=seed, stream_cursors=normalize_cursors(raw_cursors))
        pairs = tuple((pair[0], pair[1]) for pair in raw_cursors)
        return cls(seed=seed, stream_cursors=normalize_cursors(pairs))

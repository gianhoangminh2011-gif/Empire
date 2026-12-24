"""Independent deterministic random streams keyed by (seed, stream_name, step)."""

from __future__ import annotations

import hashlib
import random


class RandomStreams:
    """Derives isolated RNGs so changing AI choices never perturbs world generation."""

    def __init__(self, master_seed: int) -> None:
        self.master_seed = int(master_seed)

    def stream(self, name: str, step: int) -> random.Random:
        token = f"{self.master_seed}:{name}:{step}".encode("utf-8")
        digest = hashlib.blake2b(token, digest_size=8).digest()
        derived_seed = int.from_bytes(digest, "big")
        return random.Random(derived_seed)

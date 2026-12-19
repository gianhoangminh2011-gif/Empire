"""Pure-stdlib SQLite persistence for ranked players, matches, and Elo history."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sqlite3
from types import TracebackType

from empire.ranked.match import PlayerRating, update_elo
from empire.world.eras import EraName

_DEFAULT_SCHEMA_PATH = Path(__file__).resolve().parents[3] / "sql" / "schema.sql"


@dataclass(frozen=True, slots=True)
class MatchRecord:
    match_id: str
    seed: int
    starting_era: EraName
    days_elapsed: int
    player_a: str
    player_b: str
    winner: str | None
    player_a_elo: float
    player_b_elo: float
    recorded_at: str


@dataclass(frozen=True, slots=True)
class EloEvent:
    match_id: str
    player_id: str
    elo_before: float
    elo_after: float
    delta: float


class RankedStore:
    """Thin transactional repository around SQLite for ranked matches."""

    def __init__(
        self,
        db_path: str | Path = ":memory:",
        *,
        schema_path: Path = _DEFAULT_SCHEMA_PATH,
    ) -> None:
        self._conn = sqlite3.connect(str(db_path))
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON;")
        ddl = schema_path.read_text(encoding="utf-8")
        self._conn.executescript(ddl)

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> RankedStore:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def ensure_player(self, player_id: str) -> PlayerRating:
        if not player_id or not player_id.strip():
            raise ValueError("player_id must be non-empty")
        with self._conn:
            self._conn.execute(
                "INSERT OR IGNORE INTO players (player_id) VALUES (?)",
                (player_id,),
            )
        return self.get_player(player_id)

    def get_player(self, player_id: str) -> PlayerRating:
        row = self._conn.execute(
            "SELECT player_id, elo, wins, losses, draws FROM players WHERE player_id = ?",
            (player_id,),
        ).fetchone()
        if row is None:
            raise KeyError(f"Unknown player: {player_id}")
        return PlayerRating(
            player_id=str(row["player_id"]),
            elo=float(row["elo"]),
            wins=int(row["wins"]),
            losses=int(row["losses"]),
            draws=int(row["draws"]),
        )

    def record_match(
        self,
        match_id: str,
        *,
        seed: int,
        starting_era: EraName,
        days_elapsed: int,
        player_a: str,
        player_b: str,
        winner: str | None,
        k_factor: float = 32.0,
    ) -> MatchRecord:
        """Persist a match result and update both players' Elo ratings atomically."""
        if player_a == player_b:
            raise ValueError("player_a and player_b must be distinct")
        if winner not in (None, player_a, player_b):
            raise ValueError("winner must be None, player_a, or player_b")

        with self._conn:
            self._conn.execute(
                "INSERT OR IGNORE INTO players (player_id) VALUES (?)",
                (player_a,),
            )
            self._conn.execute(
                "INSERT OR IGNORE INTO players (player_id) VALUES (?)",
                (player_b,),
            )
            ra = self.get_player(player_a)
            rb = self.get_player(player_b)

            if winner is None:
                new_a, new_b = update_elo(ra.elo, rb.elo, k_factor=k_factor, is_draw=True)
                wins_a, losses_a, draws_a = ra.wins, ra.losses, ra.draws + 1
                wins_b, losses_b, draws_b = rb.wins, rb.losses, rb.draws + 1
            elif winner == player_a:
                new_a, new_b = update_elo(ra.elo, rb.elo, k_factor=k_factor, is_draw=False)
                wins_a, losses_a, draws_a = ra.wins + 1, ra.losses, ra.draws
                wins_b, losses_b, draws_b = rb.wins, rb.losses + 1, rb.draws
            else:
                new_b, new_a = update_elo(rb.elo, ra.elo, k_factor=k_factor, is_draw=False)
                wins_a, losses_a, draws_a = ra.wins, ra.losses + 1, ra.draws
                wins_b, losses_b, draws_b = rb.wins + 1, rb.losses, rb.draws

            self._conn.execute(
                """
                INSERT INTO matches (
                    match_id, seed, starting_era, days_elapsed,
                    player_a, player_b, winner, player_a_elo, player_b_elo
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    match_id,
                    seed,
                    starting_era,
                    days_elapsed,
                    player_a,
                    player_b,
                    winner,
                    new_a,
                    new_b,
                ),
            )
            self._conn.execute(
                "UPDATE players SET elo = ?, wins = ?, losses = ?, draws = ? WHERE player_id = ?",
                (new_a, wins_a, losses_a, draws_a, player_a),
            )
            self._conn.execute(
                "UPDATE players SET elo = ?, wins = ?, losses = ?, draws = ? WHERE player_id = ?",
                (new_b, wins_b, losses_b, draws_b, player_b),
            )
            self._conn.executemany(
                """
                INSERT INTO elo_history (match_id, player_id, elo_before, elo_after, delta)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (match_id, player_a, ra.elo, new_a, round(new_a - ra.elo, 1)),
                    (match_id, player_b, rb.elo, new_b, round(new_b - rb.elo, 1)),
                ],
            )

        row = self._conn.execute(
            """
            SELECT match_id, seed, starting_era, days_elapsed,
                   player_a, player_b, winner, player_a_elo, player_b_elo, recorded_at
            FROM matches WHERE match_id = ?
            """,
            (match_id,),
        ).fetchone()
        return MatchRecord(
            match_id=str(row["match_id"]),
            seed=int(row["seed"]),
            starting_era=row["starting_era"],
            days_elapsed=int(row["days_elapsed"]),
            player_a=str(row["player_a"]),
            player_b=str(row["player_b"]),
            winner=None if row["winner"] is None else str(row["winner"]),
            player_a_elo=float(row["player_a_elo"]),
            player_b_elo=float(row["player_b_elo"]),
            recorded_at=str(row["recorded_at"]),
        )

    def get_leaderboard(self, limit: int = 20) -> tuple[PlayerRating, ...]:
        rows = self._conn.execute(
            """
            SELECT player_id, elo, wins, losses, draws
            FROM players
            ORDER BY elo DESC, wins DESC, player_id ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return tuple(
            PlayerRating(
                player_id=str(r["player_id"]),
                elo=float(r["elo"]),
                wins=int(r["wins"]),
                losses=int(r["losses"]),
                draws=int(r["draws"]),
            )
            for r in rows
        )

    def get_elo_history(self, player_id: str, limit: int = 50) -> tuple[EloEvent, ...]:
        rows = self._conn.execute(
            """
            SELECT match_id, player_id, elo_before, elo_after, delta
            FROM elo_history
            WHERE player_id = ?
            ORDER BY event_id DESC
            LIMIT ?
            """,
            (player_id, limit),
        ).fetchall()
        return tuple(
            EloEvent(
                match_id=str(r["match_id"]),
                player_id=str(r["player_id"]),
                elo_before=float(r["elo_before"]),
                elo_after=float(r["elo_after"]),
                delta=float(r["delta"]),
            )
            for r in rows
        )

    def get_recent_matches(self, limit: int = 20) -> tuple[MatchRecord, ...]:
        rows = self._conn.execute(
            """
            SELECT match_id, seed, starting_era, days_elapsed,
                   player_a, player_b, winner, player_a_elo, player_b_elo, recorded_at
            FROM matches
            ORDER BY rowid DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return tuple(
            MatchRecord(
                match_id=str(r["match_id"]),
                seed=int(r["seed"]),
                starting_era=r["starting_era"],
                days_elapsed=int(r["days_elapsed"]),
                player_a=str(r["player_a"]),
                player_b=str(r["player_b"]),
                winner=None if r["winner"] is None else str(r["winner"]),
                player_a_elo=float(r["player_a_elo"]),
                player_b_elo=float(r["player_b_elo"]),
                recorded_at=str(r["recorded_at"]),
            )
            for r in rows
        )

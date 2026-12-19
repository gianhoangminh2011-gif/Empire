-- Ranked storage schema for Empire Bots (feat/ranked-storage).
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS players (
    player_id TEXT PRIMARY KEY,
    elo       REAL    NOT NULL DEFAULT 1200.0,
    wins      INTEGER NOT NULL DEFAULT 0 CHECK (wins >= 0),
    losses    INTEGER NOT NULL DEFAULT 0 CHECK (losses >= 0),
    draws     INTEGER NOT NULL DEFAULT 0 CHECK (draws >= 0)
);

CREATE TABLE IF NOT EXISTS matches (
    match_id      TEXT    PRIMARY KEY,
    seed          INTEGER NOT NULL,
    starting_era  TEXT    NOT NULL CHECK (starting_era IN ('ancient', 'medieval', 'early_modern')),
    days_elapsed  INTEGER NOT NULL CHECK (days_elapsed >= 0),
    player_a      TEXT    NOT NULL REFERENCES players(player_id),
    player_b      TEXT    NOT NULL REFERENCES players(player_id),
    winner        TEXT    CHECK (winner IS NULL OR winner = player_a OR winner = player_b),
    player_a_elo  REAL    NOT NULL,
    player_b_elo  REAL    NOT NULL,
    recorded_at   TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    CHECK (player_a <> player_b)
);

CREATE TABLE IF NOT EXISTS elo_history (
    event_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id   TEXT    NOT NULL REFERENCES matches(match_id) ON DELETE CASCADE,
    player_id  TEXT    NOT NULL REFERENCES players(player_id),
    elo_before REAL    NOT NULL,
    elo_after  REAL    NOT NULL,
    delta      REAL    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_players_elo ON players(elo DESC, wins DESC);
CREATE INDEX IF NOT EXISTS idx_elo_history_player ON elo_history(player_id, event_id DESC);

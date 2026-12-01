-- The results check (spec 2026-11-27 automatic refresh, 4.4): one row a check that ended, and
-- one row a filing that made a company a candidate.
CREATE TABLE results_checks (
    id INTEGER PRIMARY KEY,
    started_at TEXT NOT NULL,
    finished_at TEXT NOT NULL,
    asked_from TEXT NOT NULL,   -- New York's dates asked of FMP
    asked_to TEXT NOT NULL,
    filings INTEGER NOT NULL,
    probed INTEGER NOT NULL,
    confirmed INTEGER NOT NULL,
    refresh_id INTEGER,         -- the scoped refresh the check started, or NULL
    error TEXT                  -- the class of the fault that ended it early, or NULL
);
CREATE TABLE results_candidates (
    symbol TEXT NOT NULL,
    accepted_at TEXT NOT NULL,  -- FMP's acceptedDate as given, New York's clock
    form TEXT NOT NULL,
    first_seen_at TEXT NOT NULL,
    last_probed_at TEXT,
    outcome TEXT NOT NULL,      -- waiting, confirmed, refreshed, dropped
    refresh_id INTEGER,         -- the scoped refresh a confirmed row went into, or NULL
    PRIMARY KEY (symbol, accepted_at)
);
CREATE INDEX results_candidates_outcome ON results_candidates (outcome, symbol);

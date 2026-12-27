-- The Quality rank (spec 2026-12-27 quality rank, 9). quality_rankings: one row a ranking; the
-- newest row of the current version is the ranking in force. quality: one row a company, under
-- its main ticker: its record, written by the value step, and its rank, written by the ranking.
CREATE TABLE quality_rankings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    refresh_id INTEGER NOT NULL REFERENCES refreshes(id),
    version TEXT NOT NULL,
    hurdle TEXT NOT NULL,
    limit_low TEXT,                -- NULL with fewer than two yearly returns
    limit_high TEXT,
    ranked INTEGER NOT NULL,
    unranked INTEGER NOT NULL,
    made_at TEXT NOT NULL
);

CREATE TABLE quality (
    symbol TEXT PRIMARY KEY,       -- the company's main ticker
    version TEXT NOT NULL,
    refresh_id INTEGER NOT NULL REFERENCES refreshes(id),  -- the refresh that wrote the record
    record TEXT NOT NULL,          -- JSON of the record
    recorded_at TEXT NOT NULL,
    ranking_id INTEGER REFERENCES quality_rankings(id),    -- NULL before the company's first ranking
    rank TEXT,                     -- JSON of the rank, or NULL
    reason TEXT                    -- why the ranking gave no rank, or NULL
);

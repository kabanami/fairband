-- The owner's transactions (spec 2026-12-09 portfolio, 8.2 and 8.7). One row a transaction he
-- records, never changed and never deleted: a correction is a reversal, a row that names the row
-- it reverses. A request's rows share its key, each at its place, so a request sent twice writes
-- once. Each entered number is decimal text. The table is keyed by ticker, as watchlist_entries
-- is: a holding is of one share class.
CREATE TABLE transactions (
    id INTEGER PRIMARY KEY,
    recorded_at TEXT NOT NULL,
    request_key TEXT NOT NULL,
    place INTEGER NOT NULL,
    kind TEXT NOT NULL CHECK (
        kind IN ('opening', 'buy', 'sell', 'dividend', 'deposit', 'withdrawal', 'reversal')
    ),
    trade_date TEXT NOT NULL,
    symbol TEXT,
    shares TEXT,
    price TEXT,       -- a buy's or a sale's price a share; an opening position's average cost
    fee TEXT,
    amount TEXT,
    note TEXT,
    reverses INTEGER REFERENCES transactions (id),
    UNIQUE (request_key, place)
);
CREATE UNIQUE INDEX transactions_reverses ON transactions (reverses);
CREATE TRIGGER transactions_never_changed BEFORE UPDATE ON transactions
BEGIN
    SELECT RAISE(ABORT, 'a transaction is never changed');
END;
CREATE TRIGGER transactions_never_deleted BEFORE DELETE ON transactions
BEGIN
    SELECT RAISE(ABORT, 'a transaction is never deleted');
END;

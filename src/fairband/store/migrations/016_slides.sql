-- A report's slide fields (spec 2026-12-17 slides view, 11). One row a submit: a second submit
-- for a report adds a row, the newest row is the deck, and nothing is deleted. The fields and the
-- cites are JSON, each cite with the source sentence the check resolved; the writer and the time
-- are stored as a report stores its own.
CREATE TABLE report_slides (
    id INTEGER PRIMARY KEY,
    report_id INTEGER NOT NULL REFERENCES reports (id),
    version TEXT NOT NULL,
    fields TEXT NOT NULL,      -- the fields document, JSON
    cites TEXT NOT NULL,       -- JSON: [{cite, ref, period?, source}]
    principal TEXT NOT NULL,
    actor TEXT,
    client TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX report_slides_report ON report_slides (report_id, id);

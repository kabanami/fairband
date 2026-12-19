-- A deck's table of the quarter by segment (spec 2026-12-19 slides segments, 9). The server
-- computes it from the filings at the write and stores it with the deck, so a later change of a
-- reading rule never changes a deck on file. A deck with no such slide holds none, and so does
-- every deck written before this migration.
ALTER TABLE report_slides ADD COLUMN segments TEXT;  -- JSON, or NULL: no quarter by segment

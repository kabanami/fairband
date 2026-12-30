-- The method that values a company (spec 2026-12-30 listed-only companies, 5.2): 'mechanical',
-- or NULL. An admitted row with NULL is listed only. Every row admitted before this names
-- 'mechanical'; an excluded row names none.
ALTER TABLE companies ADD COLUMN valued_by TEXT;
UPDATE companies SET valued_by = 'mechanical' WHERE eligible;

-- The main tickers no full refresh under the share classes ruled (spec 2026-12-30 listed-only
-- companies). Migration 014's fill gave each company on file a main ticker and dated it to the
-- newest full refresh that admitted it; for a company no universe admitted then, its choice was
-- a guess, the ticker with the newest snapshot. A main ticker whose newest full refresh started
-- before 014 was applied loses that date and stays main, its first full refresh kept: it then
-- reads as a new company's main ticker does, not on file (`store.tickers.mains_on_file`), and the
-- next full refresh rules the company's main ticker by the default answer and the volume
-- (`refresh.classes.main_of`). The bound is the first full refresh that started at or after
-- 014's `applied_at`; both times are UTC ISO 8601 texts of one form, so their text order is their
-- time order. Where no full refresh started after it, a new store's case too, the comparison is
-- with NULL and no row changes.
UPDATE tickers SET last_refresh_id = NULL
WHERE main AND last_refresh_id IS NOT NULL
  AND last_refresh_id < (
      SELECT MIN(r.id) FROM refreshes r
      WHERE r.kind = 'full'
        AND r.started_at >= (SELECT applied_at FROM schema_versions WHERE version = 14));

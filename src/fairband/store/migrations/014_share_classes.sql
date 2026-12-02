-- Share classes (spec 2026-12-02): a company above its tickers. One row a ticker; a row is
-- never deleted, so a ticker that left the universe still names its company.
CREATE TABLE company_ids (id INTEGER PRIMARY KEY AUTOINCREMENT);
CREATE TABLE tickers (
    symbol TEXT PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES company_ids (id),
    cik TEXT,                           -- FMP's profile, digits with no leading zero
    main INTEGER NOT NULL DEFAULT 0,    -- the ticker the engine reads the company through
    linked INTEGER NOT NULL DEFAULT 0,  -- passed the link rule at the newest full refresh
    first_refresh_id INTEGER,           -- the first full refresh that admitted it
    last_refresh_id INTEGER             -- the newest
);
CREATE INDEX tickers_company ON tickers (company_id);
CREATE INDEX tickers_cik ON tickers (cik);
CREATE UNIQUE INDEX tickers_main ON tickers (company_id) WHERE main = 1;

-- The fill (spec 5.1 and 5.13). A scratch table holds every ticker Fairband knows of, its CIK,
-- the average volume its profile gives and, once numbered, its company id.
CREATE TEMP TABLE share_class_fill (
    symbol TEXT NOT NULL PRIMARY KEY,
    cik TEXT,
    volume REAL NOT NULL,
    company_id INTEGER
);

-- First the tickers with a usable stored profile: an answer to FMP's `profile` for the symbol
-- with HTTP 200, no error and a payload that is JSON. The profile object is the payload's first
-- item, or the payload itself when it is an object. Its `cik` is read as
-- `fairband.vendors.normalize_fmp.cik_text` reads it: a text or a whole number, its JSON white
-- space trimmed and its leading zeros removed; none where that leaves an empty text or a
-- character that is no digit. A ticker's CIK is the CIK of its newest usable profile that gives
-- one, and none when no usable profile gives one: a profile with no CIK (FMP's error object, a
-- field FMP leaves out) says nothing about the company, as `store.tickers.place` reads it. Its
-- volume is the `averageVolume` of its newest usable profile, a missing one read as 0. The guard
-- on the payload stands in each read, so that no order in which the conditions are read reaches
-- one that is not JSON.
INSERT INTO share_class_fill (symbol, cik, volume)
WITH usable AS (
    SELECT id, symbol, CASE WHEN json_valid(payload) THEN payload END AS payload
    FROM vendor_responses
    WHERE provider = 'fmp' AND endpoint = 'profile' AND symbol IS NOT NULL
      AND http_status = 200 AND error IS NULL AND json_valid(payload)
),
profiles AS (
    SELECT id,
           symbol,
           CASE
             WHEN json_type(payload, '$[0]') = 'object' THEN json_extract(payload, '$[0]')
             WHEN json_type(payload) = 'object' THEN payload
           END AS profile
    FROM usable
),
fields AS (
    SELECT id,
           symbol,
           CASE
             WHEN json_type(profile, '$.cik') IN ('text', 'integer')
             THEN ltrim(trim(CAST(json_extract(profile, '$.cik') AS TEXT), char(32, 9, 10, 13)), '0')
           END AS digits,
           CASE
             WHEN json_type(profile, '$.averageVolume') IN ('integer', 'real')
             THEN json_extract(profile, '$.averageVolume')
             ELSE 0
           END AS volume
    FROM profiles
),
parsed AS (
    SELECT id,
           symbol,
           CASE WHEN digits <> '' AND digits NOT GLOB '*[^0-9]*' THEN digits END AS cik,
           volume
    FROM fields
),
ranked AS (
    SELECT symbol,
           ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY id DESC) AS newest,
           FIRST_VALUE(cik) OVER (PARTITION BY symbol ORDER BY cik IS NULL, id DESC) AS cik,
           volume
    FROM parsed
)
SELECT symbol, cik, volume
FROM ranked
WHERE newest = 1;

-- Then every other ticker that a snapshot or a research record of 5.7 names, with no CIK.
INSERT OR IGNORE INTO share_class_fill (symbol, cik, volume)
SELECT symbol, NULL, 0
FROM (
    SELECT symbol FROM snapshots
    UNION SELECT symbol FROM moat_classes
    UNION SELECT symbol FROM overrides
    UNION SELECT symbol FROM notes
    UNION SELECT symbol FROM findings
    UNION SELECT symbol FROM kill_criteria
    UNION SELECT symbol FROM news_items
    UNION SELECT symbol FROM guidance
    UNION SELECT symbol FROM derivations
    UNION SELECT symbol FROM reports
    UNION SELECT symbol FROM judgments
    UNION SELECT symbol FROM work_items
    UNION SELECT symbol FROM ledger
    UNION SELECT symbol FROM secondary_valuations
    UNION SELECT symbol FROM sensitivities
    UNION SELECT symbol FROM held_reviews
)
WHERE symbol IS NOT NULL;

-- The ids: one for each CIK, in the order of the CIK's first ticker by symbol; then one for each
-- ticker with no CIK, in symbol order. The tickers of one CIK share its id.
UPDATE share_class_fill
SET company_id = numbered.id
FROM (
    SELECT symbol,
           DENSE_RANK() OVER (
             ORDER BY cik IS NULL, CASE WHEN cik IS NULL THEN symbol ELSE first END
           ) AS id
    FROM (SELECT symbol, cik, MIN(symbol) OVER (PARTITION BY cik) AS first FROM share_class_fill)
) AS numbered
WHERE numbered.symbol = share_class_fill.symbol;

INSERT INTO company_ids (id)
SELECT DISTINCT company_id FROM share_class_fill ORDER BY company_id;

INSERT INTO tickers (symbol, company_id, cik)
SELECT symbol, company_id, cik FROM share_class_fill ORDER BY symbol;

-- The main ticker (spec 5.13): a company's one ticker; else, among its tickers that the latest
-- universe admits (the eligible rows of the greatest refresh that admitted any, as
-- `store.companies.latest_companies` reads it), first one whose newest snapshot has a value, then
-- the highest average volume, then the alphabet. With none in the latest universe: the ticker
-- with the newest snapshot, else the first in the alphabet. No ticker is linked until a full
-- refresh rules so.
WITH universe AS (
    SELECT MAX(refresh_id) AS id FROM companies WHERE eligible
),
candidates AS (
    SELECT f.symbol,
           f.company_id,
           f.volume,
           EXISTS (
             SELECT 1 FROM companies c
             WHERE c.symbol = f.symbol AND c.refresh_id = (SELECT id FROM universe) AND c.eligible
           ) AS admitted,
           (SELECT MAX(s.id) FROM snapshots s WHERE s.symbol = f.symbol) AS newest
    FROM share_class_fill f
),
ranked AS (
    SELECT c.symbol,
           ROW_NUMBER() OVER (
             PARTITION BY c.company_id
             ORDER BY c.admitted DESC,
                      CASE WHEN c.admitted THEN COALESCE(
                        (SELECT s.value IS NOT NULL FROM snapshots s WHERE s.id = c.newest), 0)
                      END DESC,
                      CASE WHEN c.admitted THEN c.volume END DESC,
                      CASE WHEN NOT c.admitted THEN c.newest END DESC,
                      c.symbol
           ) AS place
    FROM candidates c
)
UPDATE tickers SET main = 1 WHERE symbol IN (SELECT symbol FROM ranked WHERE place = 1);

-- A ticker's first and last full refresh: the least and the greatest id of the full refreshes
-- whose universe admits it.
UPDATE tickers
SET first_refresh_id = (
        SELECT MIN(c.refresh_id)
        FROM companies c
        JOIN refreshes r ON r.id = c.refresh_id
        WHERE c.symbol = tickers.symbol AND c.eligible AND r.kind = 'full'),
    last_refresh_id = (
        SELECT MAX(c.refresh_id)
        FROM companies c
        JOIN refreshes r ON r.id = c.refresh_id
        WHERE c.symbol = tickers.symbol AND c.eligible AND r.kind = 'full');

DROP TABLE temp.share_class_fill;

-- The research records (spec 5.7): eleven tables gain the company of each row's ticker, which
-- the fill above gave every ticker a record names. A row keeps its ticker in `symbol`, the ticker
-- it was written under, and a read by a ticker reads its company's rows. A ledger row that names
-- no ticker has no company.
ALTER TABLE overrides ADD COLUMN company_id INTEGER;
UPDATE overrides
SET company_id = (SELECT t.company_id FROM tickers t WHERE t.symbol = overrides.symbol);
CREATE INDEX overrides_company ON overrides (company_id);

ALTER TABLE notes ADD COLUMN company_id INTEGER;
UPDATE notes
SET company_id = (SELECT t.company_id FROM tickers t WHERE t.symbol = notes.symbol);
CREATE INDEX notes_company ON notes (company_id);

ALTER TABLE findings ADD COLUMN company_id INTEGER;
UPDATE findings
SET company_id = (SELECT t.company_id FROM tickers t WHERE t.symbol = findings.symbol);
CREATE INDEX findings_company ON findings (company_id);

ALTER TABLE kill_criteria ADD COLUMN company_id INTEGER;
UPDATE kill_criteria
SET company_id = (SELECT t.company_id FROM tickers t WHERE t.symbol = kill_criteria.symbol);
CREATE INDEX kill_criteria_company ON kill_criteria (company_id);

ALTER TABLE news_items ADD COLUMN company_id INTEGER;
UPDATE news_items
SET company_id = (SELECT t.company_id FROM tickers t WHERE t.symbol = news_items.symbol);
CREATE INDEX news_items_company ON news_items (company_id);

ALTER TABLE guidance ADD COLUMN company_id INTEGER;
UPDATE guidance
SET company_id = (SELECT t.company_id FROM tickers t WHERE t.symbol = guidance.symbol);
CREATE INDEX guidance_company ON guidance (company_id);

ALTER TABLE derivations ADD COLUMN company_id INTEGER;
UPDATE derivations
SET company_id = (SELECT t.company_id FROM tickers t WHERE t.symbol = derivations.symbol);
CREATE INDEX derivations_company ON derivations (company_id);

ALTER TABLE judgments ADD COLUMN company_id INTEGER;
UPDATE judgments
SET company_id = (SELECT t.company_id FROM tickers t WHERE t.symbol = judgments.symbol);
CREATE INDEX judgments_company ON judgments (company_id);

ALTER TABLE ledger ADD COLUMN company_id INTEGER;
UPDATE ledger
SET company_id = (SELECT t.company_id FROM tickers t WHERE t.symbol = ledger.symbol);
CREATE INDEX ledger_company ON ledger (company_id);

ALTER TABLE secondary_valuations ADD COLUMN company_id INTEGER;
UPDATE secondary_valuations
SET company_id = (SELECT t.company_id FROM tickers t WHERE t.symbol = secondary_valuations.symbol);
CREATE INDEX secondary_valuations_company ON secondary_valuations (company_id);

ALTER TABLE sensitivities ADD COLUMN company_id INTEGER;
UPDATE sensitivities
SET company_id = (SELECT t.company_id FROM tickers t WHERE t.symbol = sensitivities.symbol);
CREATE INDEX sensitivities_company ON sensitivities (company_id);

-- The four tables that hold one record a company (spec 5.7): the held review, the owner's or an
-- agent's moat class, the reports' revisions and the open work item. Each gains the company of its
-- row's ticker, as the eleven above; a file row of the moat table is a row of the file's ticker and
-- holds none. Where two tickers of one company each hold a record, the rules of one a company are
-- the merge's (`store.tickers.merge`): the held review made last stands, the class written last
-- stands, the revisions are numbered again from 1 in the order the reports were written, and every
-- work item stays as it is.
ALTER TABLE held_reviews ADD COLUMN company_id INTEGER;
UPDATE held_reviews
SET company_id = (SELECT t.company_id FROM tickers t WHERE t.symbol = held_reviews.symbol);
DELETE FROM held_reviews
WHERE symbol IN (
    SELECT symbol
    FROM (SELECT symbol,
                 ROW_NUMBER() OVER (
                   PARTITION BY company_id ORDER BY made_at DESC, review_id DESC
                 ) AS place
          FROM held_reviews)
    WHERE place > 1);
CREATE UNIQUE INDEX held_reviews_company ON held_reviews (company_id);

ALTER TABLE moat_classes ADD COLUMN company_id INTEGER;
UPDATE moat_classes
SET company_id = (SELECT t.company_id FROM tickers t WHERE t.symbol = moat_classes.symbol)
WHERE source <> 'file';
DELETE FROM moat_classes
WHERE symbol IN (
    SELECT symbol
    FROM (SELECT symbol,
                 ROW_NUMBER() OVER (PARTITION BY company_id ORDER BY at DESC, rowid DESC) AS place
          FROM moat_classes
          WHERE source <> 'file')
    WHERE place > 1);
CREATE UNIQUE INDEX moat_classes_judged ON moat_classes (company_id) WHERE source <> 'file';

-- The revisions are numbered in two passes, the first to negative numbers: the table keeps its
-- UNIQUE (symbol, revision), which one pass could meet among its own rows. A company whose reports
-- name one ticker keeps its numbers.
ALTER TABLE reports ADD COLUMN company_id INTEGER;
UPDATE reports
SET company_id = (SELECT t.company_id FROM tickers t WHERE t.symbol = reports.symbol);
UPDATE reports
SET revision = -numbered.revision
FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY company_id ORDER BY id) AS revision
    FROM reports
    WHERE company_id IN (
        SELECT company_id FROM reports GROUP BY company_id HAVING COUNT(DISTINCT symbol) > 1)
) AS numbered
WHERE numbered.id = reports.id;
UPDATE reports SET revision = -revision WHERE revision < 0;
CREATE UNIQUE INDEX reports_company_revision ON reports (company_id, revision);

ALTER TABLE work_items ADD COLUMN company_id INTEGER;
UPDATE work_items
SET company_id = (SELECT t.company_id FROM tickers t WHERE t.symbol = work_items.symbol);
CREATE INDEX work_items_company ON work_items (company_id);

-- A linked ticker's copy names the main ticker's snapshot it was made from (spec 5.6).
ALTER TABLE snapshots ADD COLUMN source_snapshot_id INTEGER;

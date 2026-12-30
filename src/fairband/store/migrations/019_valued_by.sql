-- The method that values a company (spec 2026-12-30 listed-only companies, 5.2): 'mechanical',
-- or NULL. An admitted row with NULL is listed only. Every row admitted before this names
-- 'mechanical'; an excluded row names none.
ALTER TABLE companies ADD COLUMN valued_by TEXT;
UPDATE companies SET valued_by = 'mechanical' WHERE eligible;

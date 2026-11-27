"""Copies one company's stored vendor answers into a scratch database made by
`../2026-11-23-refresh-experience-mockup/make_scratch.py`, so its company page's Overview has the
data it reads: from the live store opened read-only, every answer stored under the company's
symbol, its observations and facts, and the answers those cite, ids kept. Run it from the
repository's root with the scratch folder and the symbol, `add_company.py <scratch>/data ADBE`; it
holds no data itself."""

import os
import sqlite3
import sys
from pathlib import Path

LIVE = os.path.expanduser("~/.local/share/fairband/fairband.db")

out = Path(sys.argv[1]) / "fairband.db"
symbol = sys.argv[2]
c = sqlite3.connect(f"file:{out}", uri=True)
c.execute(f"ATTACH 'file:{LIVE}?mode=ro' AS live")
for table in ("observations", "facts"):
    c.execute(
        f"INSERT OR IGNORE INTO main.{table} SELECT * FROM live.{table} WHERE symbol = ?", (symbol,)
    )
c.execute(
    "INSERT OR IGNORE INTO main.vendor_responses SELECT * FROM live.vendor_responses"
    " WHERE symbol = ? OR id IN (SELECT response_id FROM main.observations WHERE symbol = ?"
    " UNION SELECT response_id FROM main.facts WHERE symbol = ?)",
    (symbol, symbol, symbol),
)
c.commit()
print(
    symbol,
    "answers", c.execute("SELECT COUNT(*) FROM main.vendor_responses").fetchone()[0],
    "observations", c.execute("SELECT COUNT(*) FROM main.observations").fetchone()[0],
)  # fmt: skip

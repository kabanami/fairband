"""Write the mockup's data: the Screen's rows and the last stored quote of each company.

Usage: make_data.py <data dir>, with the live server on 127.0.0.1:8470.
Throwaway code. It reads the live server and, read-only, the live store, and writes vendor data:
give it a folder outside the repository.
"""

import json
import os
import sqlite3
import sys
import urllib.request
from pathlib import Path

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)

with urllib.request.urlopen("http://127.0.0.1:8470/api/screen", timeout=30) as answer:
    (out / "screen.json").write_bytes(answer.read())

store = os.path.expanduser("~/.local/share/fairband/fairband.db")
conn = sqlite3.connect(f"file:{store}?mode=ro", uri=True)
ids = conn.execute(
    "select id from vendor_responses where endpoint = 'batch-quote' order by id desc limit 16"
).fetchall()
quotes: dict[str, dict[str, float | None]] = {}
for (response_id,) in ids:
    payload = conn.execute(
        "select payload from vendor_responses where id = ?", (response_id,)
    ).fetchone()[0]
    for quote in json.loads(payload):
        quotes.setdefault(
            quote["symbol"],
            {key: quote.get(key) for key in ("price", "change", "previousClose")},
        )
(out / "quotes.json").write_text(json.dumps(quotes))
print(len(quotes), "quotes")

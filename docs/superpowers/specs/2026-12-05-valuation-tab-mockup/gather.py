"""Gather one company's answers for the Valuation tab's mockup from the running server.

    python -I gather.py <symbol> <out dir>

It writes <out dir>/detail.json, the company's detail; <out dir>/overrides.json, its overrides;
and <out dir>/logo.bin, its logo. The server runs on port 8470. The files hold vendor data: they
stay outside the repository."""

import sys
import urllib.request
from pathlib import Path

symbol, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:8470/api/"


def fetch(path: str) -> bytes:
    request = urllib.request.Request(BASE + path, headers={"X-Fairband-Request": "1"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


company = f"companies/{symbol}"
(out / "detail.json").write_bytes(fetch(company))
(out / "overrides.json").write_bytes(fetch(f"{company}/overrides"))
(out / "logo.bin").write_bytes(fetch(f"{company}/logo"))
print(symbol, "in", out)

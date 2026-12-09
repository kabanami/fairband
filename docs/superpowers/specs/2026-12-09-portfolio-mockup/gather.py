"""Gather the Screen's rows for the Portfolio page's mockup from the running server.

    python -I gather.py <out dir>

It writes <out dir>/screen.json. The server runs on port 8470. The file holds vendor data: it
stays outside the repository."""

import sys
import urllib.request
from pathlib import Path

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
with urllib.request.urlopen("http://127.0.0.1:8470/api/screen", timeout=120) as answer:
    (out / "screen.json").write_bytes(answer.read())
print("screen.json in", out)

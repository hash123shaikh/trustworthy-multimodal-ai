"""Download one large file over several connections, resume it, and check its SHA-256. Standard library only.

    python scripts/fetch.py URL OUT SHA256 [connections]
"""
import hashlib
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CHUNK = 8 << 20


def fetch(url: str, out: Path, sha256: str, connections: int = 12) -> None:
    with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30) as r:
        size = int(r.headers["Content-Length"])
    parts = Path(str(out) + ".parts")
    parts.mkdir(parents=True, exist_ok=True)

    def one(i: int) -> Path:
        a, b = i * CHUNK, min(size, (i + 1) * CHUNK) - 1
        p = parts / f"{i:05d}"
        for attempt in range(8):
            if p.exists() and p.stat().st_size == b - a + 1:
                return p
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": f"bytes={a}-{b}"}), timeout=30) as r:
                    if r.status != 206:
                        raise OSError(f"server ignored the range: {r.status}")
                    p.write_bytes(r.read())
            except OSError:
                time.sleep(1 + attempt)
        raise RuntimeError(f"part {i} failed")

    with ThreadPoolExecutor(connections) as ex:
        files = list(ex.map(one, range((size + CHUNK - 1) // CHUNK)))
    h = hashlib.sha256()
    with open(out, "wb") as f:
        for p in files:
            d = p.read_bytes()
            h.update(d)
            f.write(d)
    if h.hexdigest() != sha256:
        out.unlink()
        raise RuntimeError("checksum mismatch: file removed")
    for p in files:
        p.unlink()
    parts.rmdir()
    print("OK", out, size)


if __name__ == "__main__":
    fetch(sys.argv[1], Path(sys.argv[2]), sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 12)

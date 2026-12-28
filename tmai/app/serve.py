"""Serve the web app on this computer only: `python -m tmai.app.serve` (real patients) or `--demo` (made-up patients).

The address is fixed to 127.0.0.1 because the real data are patient-level.
"""
import argparse
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from tmai.config import ROOT

WEB, DATA = ROOT / "web", ROOT / "runs" / "web"


class Handler(SimpleHTTPRequestHandler):
    web, data = WEB, DATA  # data = None: demo only

    def translate_path(self, path: str) -> str:
        """/data/... reads the private export, everything else reads web/. Nothing outside these two folders is served."""
        rel = unquote(urlsplit(path).path).lstrip("/")
        root = self.web
        if rel.split("/")[0] == "data":
            if self.data is None:
                return str(self.web / "missing")
            root, rel = self.data, rel[5:]
        full = (Path(root) / rel).resolve()
        return str(full) if full.is_relative_to(Path(root).resolve()) else str(self.web / "missing")

    def do_GET(self):
        # Another website must not be able to read patient data through this browser (DNS rebinding).
        if (self.headers.get("Host") or "").rsplit(":", 1)[0] not in ("127.0.0.1", "localhost"):
            return self.send_error(403)
        if urlsplit(self.path).path == "/source.json" and self.data is not None:
            body = json.dumps({"base": "data"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        return super().do_GET()

    def list_directory(self, path):
        return self.send_error(404)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def log_message(self, *args):
        pass


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--port", type=int, default=8600)
    a.add_argument("--demo", action="store_true")
    a = a.parse_args()
    if not a.demo and not (DATA / "index.json").exists():
        raise SystemExit("No exported data. Run `python experiments/07_app/export_web.py` first, or add --demo.")
    if a.demo:
        Handler.data = None
    print(f"Open http://127.0.0.1:{a.port}  (Ctrl+C stops it)", flush=True)
    try:
        ThreadingHTTPServer(("127.0.0.1", a.port), Handler).serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

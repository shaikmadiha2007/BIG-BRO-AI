"""BIG BRO server (stdlib only: no pip install needed).
Serves the JSON API under /api and the frontend (frontend/public at /, frontend/src at /src)."""
import json
import mimetypes
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.api.routes import handle  # noqa: E402
from app.config import settings  # noqa: E402
from app.database import db  # noqa: E402


class Handler(BaseHTTPRequestHandler):
    server_version = "BigBro/1.0"

    def log_message(self, fmt, *args):
        sys.stdout.write("%s - %s\n" % (self.address_string(), fmt % args))
        sys.stdout.flush()

    # ---- helpers
    def _send(self, status, payload, ctype="application/json; charset=utf-8", raw=False):
        data = payload if raw else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _token(self):
        auth = self.headers.get("Authorization", "")
        return auth[7:] if auth.startswith("Bearer ") else ""

    def _api(self, method):
        u = urlparse(self.path)
        body = {}
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            try:
                body = json.loads(self.rfile.read(min(length, 1_000_000)).decode("utf-8") or "{}")
            except ValueError:
                return self._send(400, {"error": "Invalid JSON"})
        try:
            status, payload = handle(method, u.path, parse_qs(u.query), body, self._token())
        except Exception as e:  # keep server alive
            print("API error:", repr(e), file=sys.stderr)
            status, payload = 500, {"error": "Server error"}
        self._send(status, payload)

    def _static(self):
        path = unquote(urlparse(self.path).path)
        if path.startswith("/src/"):
            root, rel = settings.FRONTEND_SRC, path[5:]
        else:
            root, rel = settings.FRONTEND_PUBLIC, path.lstrip("/") or "index.html"
        f = (root / rel).resolve()
        if root.resolve() not in f.parents and f != root.resolve():
            return self._send(403, {"error": "Forbidden"})
        if not f.is_file():
            f = settings.FRONTEND_PUBLIC / "index.html"   # SPA fallback
            if not f.is_file():
                return self._send(404, {"error": "Frontend not found"})
        ctype = mimetypes.guess_type(str(f))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        self._send(200, f.read_bytes(), ctype, raw=True)

    # ---- verbs
    def do_GET(self):
        self._api("GET") if self.path.startswith("/api/") else self._static()

    do_HEAD = do_GET

    def do_POST(self):
        self._api("POST")

    def do_PUT(self):
        self._api("PUT")

    def do_DELETE(self):
        self._api("DELETE")


def main():
    mimetypes.add_type("application/javascript", ".js")
    mimetypes.add_type("application/manifest+json", ".json")
    db.init_db()
    srv = ThreadingHTTPServer((settings.HOST, settings.PORT), Handler)
    print(f"BIG BRO running -> http://localhost:{settings.PORT}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Serve the Q3 Renewal Tracker board, read-only.

Default: http://127.0.0.1:8765, this computer only.
--share: listens on the local network and requires a password (HTTP basic auth).
The password is random, generated at each start, printed once, and never written to disk.
Stop with Ctrl+C or by closing the terminal.
"""
import argparse
import base64
import hmac
import json
import os
import re
import secrets
import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Only these paths are served. Everything else is 404.
ROUTES = {
    "/": (os.path.join(ROOT, "board", "index.html"), "text/html; charset=utf-8"),
    "/index.html": (os.path.join(ROOT, "board", "index.html"), "text/html; charset=utf-8"),
    "/data/accounts.json": (os.path.join(ROOT, "data", "accounts.json"), "application/json"),
    "/data/weekly_scores.json": (os.path.join(ROOT, "out", "latest", "weekly_scores.json"), "application/json"),
    "/data/score_history.json": (os.path.join(ROOT, "out", "latest", "score_history.json"), "application/json"),
}
# Outreach: data/outreach.json holds customer emails. The board gets a cleaned copy only:
# the fields it shows, no recipients, notes or draft ids, and any email address in text masked.
OUTREACH = os.path.join(ROOT, "data", "outreach.json")
EMAIL_RE = re.compile(r"[\w.+-]+@(?:[\w-]+(?:\.[\w-]+)+)?")  # full addresses and bare mailbox names ("team@")
ITEM_FIELDS = ("date", "channel", "type", "what", "status", "next", "replied", "reply_date")


def _mask(v):
    return EMAIL_RE.sub("[email]", v) if isinstance(v, str) else v


def outreach_public():
    with open(OUTREACH, encoding="utf-8") as f:
        d = json.load(f)
    rows = d.items() if isinstance(d, dict) else ((str(r.get("id")), r) for r in d if isinstance(r, dict))
    out = {}
    for k, v in rows:
        if str(k).startswith("_") or not isinstance(v, dict):
            continue
        c, le = v.get("contact") or {}, v.get("last_email") or {}
        out[str(k)] = {
            "outreach": [{f: _mask(o[f]) for f in ITEM_FIELDS if f in o} for o in (v.get("outreach") or []) if isinstance(o, dict)],
            "contact": {f: _mask(c[f]) for f in ("kind", "label", "due") if f in c},
            "last_email": {f: _mask(le[f]) for f in ("date", "subject", "threads") if f in le},
        }
    return json.dumps(out, ensure_ascii=False).encode("utf-8")


# Local Inter font files (SIL OFL), served from board/fonts/. Only .woff2 files found at start.
FONT_DIR = os.path.join(ROOT, "board", "fonts")
if os.path.isdir(FONT_DIR):
    for _f in sorted(os.listdir(FONT_DIR)):
        if _f.endswith(".woff2") and "/" not in _f:
            ROUTES["/fonts/" + _f] = (os.path.join(FONT_DIR, _f), "font/woff2")
# The page may load only from this server: no fonts, scripts or requests to anywhere else.
CSP = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
       "connect-src 'self'; font-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


def make_handler(password):
    expected = None
    if password:
        expected = "Basic " + base64.b64encode(("board:" + password).encode()).decode()

    class Handler(BaseHTTPRequestHandler):
        server_version = "Q3Board"
        sys_version = ""

        def log_message(self, fmt, *args):
            # No request logging: paths, addresses and data stay out of the terminal and any file.
            pass

        def _authorised(self):
            if expected is None:
                return True
            got = self.headers.get("Authorization", "")
            return hmac.compare_digest(got.encode(), expected.encode())

        def _send(self, code, body=b"", ctype="text/plain; charset=utf-8", head=False, extra=None):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", CSP)
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            if not head:
                self.wfile.write(body)

        def _serve(self, head):
            if not self._authorised():
                self._send(401, b"Password required.\n", head=head,
                           extra={"WWW-Authenticate": 'Basic realm="Q3 Renewal Tracker", charset="UTF-8"'})
                return
            path = self.path.split("?", 1)[0]
            if path == "/data/outreach.json":
                try:
                    body = outreach_public()
                except (OSError, ValueError):
                    self._send(404, b"No outreach data.\n", head=head)
                    return
                self._send(200, body, "application/json", head=head)
                return
            route = ROUTES.get(path)
            if not route:
                self._send(404, b"Not found.\n", head=head)
                return
            fpath, ctype = route
            try:
                with open(fpath, "rb") as f:
                    body = f.read()
            except OSError:
                self._send(503, b"Data file is missing. Run the observer first.\n", head=head)
                return
            self._send(200, body, ctype, head=head)

        def do_GET(self):
            self._serve(head=False)

        def do_HEAD(self):
            self._serve(head=True)

        def _refuse(self):
            self._send(405, b"Read-only board.\n", extra={"Allow": "GET, HEAD"})

        do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = _refuse

    return Handler


def lan_ip():
    # Connecting a UDP socket sends no packet; it only asks the OS which interface it would use.
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def main():
    ap = argparse.ArgumentParser(description="Serve the Q3 Renewal Tracker board (read-only).")
    ap.add_argument("--share", action="store_true",
                    help="listen on the local network (0.0.0.0) and require a password")
    ap.add_argument("--port", type=int, default=8765, help="port (default 8765)")
    a = ap.parse_args()

    host = "0.0.0.0" if a.share else "127.0.0.1"
    password = secrets.token_urlsafe(16) if a.share else None
    try:
        httpd = ThreadingHTTPServer((host, a.port), make_handler(password))
    except OSError as e:
        print(f"Could not start on port {a.port}: {e}. Try --port 8766.", file=sys.stderr)
        sys.exit(1)

    print("Q3 Renewal Tracker board, read-only.")
    if a.share:
        ip = lan_ip()
        print(f"  Address:  http://{ip or '<this-computer-ip>'}:{a.port}/   (also http://127.0.0.1:{a.port}/)")
        print("  User:     board")
        print(f"  Password: {password}   (new at each start, not saved anywhere)")
        print("WARNING: anyone on this network with the password can see customer names and ARR.")
        print("WARNING: traffic is plain HTTP, so share only on a network you trust.")
    else:
        print(f"  Address:  http://127.0.0.1:{a.port}/   (this computer only)")
        print("NOTE: the board shows customer names and ARR.")
    print("The server stops when you press Ctrl+C or close this terminal.")
    sys.stdout.flush()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        print("\nBoard stopped.")


if __name__ == "__main__":
    main()

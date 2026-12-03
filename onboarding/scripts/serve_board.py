#!/usr/bin/env python3
"""Serve the Onboarding & Adoption board from cs-engine.

Usage: python3 onboarding/scripts/serve_board.py [--port 8765] [--no-build]
Builds the board, then serves onboarding/out/latest/site/ at http://localhost:PORT/.
Open http://localhost:PORT/rebuild to rebuild from the current data without restarting.
Read-only for data. Stop with Ctrl+C.
"""
import argparse, functools, http.server, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT / "out" / "latest" / "site"


def build():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_board.py")], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


class H(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?")[0] == "/rebuild":
            code, msg = build()
            self.send_response(302 if code == 0 else 500)
            if code == 0:
                self.send_header("Location", "/")
                self.end_headers()
            else:
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write(msg.encode())
            return
        super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-build", action="store_true")
    a = ap.parse_args()
    if not a.no_build:
        code, msg = build()
        print(msg)
        if code:
            sys.exit("build failed, nothing served")
    if not (SITE / "index.html").exists():
        sys.exit("no board built yet: run without --no-build")
    handler = functools.partial(H, directory=str(SITE))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", a.port), handler)
    print("Board at http://localhost:%d/  (rebuild: /rebuild, stop: Ctrl+C)" % a.port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

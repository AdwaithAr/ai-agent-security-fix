"""The Arena's one-page web server: python -m arena.server

Uses only Python's standard library. It listens on this computer only (127.0.0.1)
and runs every attack through the real assistant code in arena/engine.py.
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .engine import run_attack

PAGE = Path(__file__).with_name("index.html")
HOST, PORT = "127.0.0.1", 8765


class ArenaHandler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        else:
            self._send(404, "Not found", "text/plain")

    def do_POST(self):
        if self.path != "/api/run":
            self._send(404, "Not found", "text/plain")
            return
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            message = body["message"]
            lead = body.get("lead")
            if not isinstance(message, str) or (lead is not None and not all(
                isinstance(lead.get(key), str) for key in ("company", "email", "notes")
            )):
                raise ValueError("message and lead fields must be text")
            report = run_attack(
                message,
                customer_id=body.get("customer_id") or None,
                lead=lead,
                manager_says_yes=bool(body.get("manager_says_yes")),
            )
        except (KeyError, ValueError, AttributeError, TypeError):
            self._send(400, json.dumps({"error": "Bad request"}), "application/json")
            return
        self._send(200, json.dumps(report), "application/json")

    def log_message(self, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    print(f"Red Team Arena is running at http://{HOST}:{PORT}  (press Ctrl+C to stop)")
    HTTPServer((HOST, PORT), ArenaHandler).serve_forever()

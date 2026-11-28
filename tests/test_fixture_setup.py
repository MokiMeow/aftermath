"""Fixture setup must tolerate bounded multi-service latency without retries."""

import asyncio
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from test_live import seed

from aftermath.config import save


async def test_fixture_setup_waits_for_slow_response_without_reposting(tmp_path):
    requests = []
    expected = {"incident_id": "inc_slow_fixture", "case": "quantity_mismatch"}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            requests.append((self.path, json.loads(body)))
            # Exceeds HTTPX's default read timeout, but fits the fixture's two
            # sequential ten-second dependency calls. This is a real socket.
            time.sleep(5.5)
            payload = json.dumps(expected).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            try:
                self.wfile.write(payload)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass  # A failing client may have already closed its socket.

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    save(tmp_path / "console.json", {
        "urls": {"buyer": f"http://127.0.0.1:{server.server_port}"},
        "tokens": {"fixture": "synthetic_fixture_credential_00000000"},
    })
    try:
        async with asyncio.timeout(35):
            assert await seed(tmp_path, "quantity_mismatch") == expected
        assert requests == [("/fixture/scenarios", {"case": "quantity_mismatch"})]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

"""Live monitoring dashboard for the virtual-pilot simulation.

``neuroflight-pilot serve`` starts a local HTTP server (default 127.0.0.1:8765):

* ``GET /``               the dashboard page;
* ``GET /api/scenarios``  scenario list and the virtual pilot's settings;
* ``GET /api/stream?scenario=..&protect=1&speed=1``  Server-Sent Events, one JSON
  sample per 1/20 s of simulated time, paced to wall-clock time / ``speed``,
  then an ``end`` event with the run summary.

Each stream runs its own simulation, so several browser tabs can compare runs.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from urllib.parse import parse_qs, urlparse

from neuroflight.pilot.gloc import SOURCE, VirtualPilot
from neuroflight.pilot.sim import SCENARIOS, simulate, summarise


def _page() -> bytes:
    return resources.files("neuroflight.pilot").joinpath("dashboard.html").read_bytes()


class Handler(BaseHTTPRequestHandler):
    pilot = VirtualPilot()
    fg: tuple[str, int] | None = None   # stream flights to FlightGear as well

    def log_message(self, *a):  # quiet
        pass

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        url = urlparse(self.path)
        if url.path == "/":
            return self._send(200, _page(), "text/html; charset=utf-8")
        if url.path == "/api/scenarios":
            body = {"scenarios": [{"id": s.id, "description": s.description,
                                   "duration_s": s.duration_s} for s in SCENARIOS.values()],
                    "pilot": asdict(self.pilot), "source": SOURCE,
                    "flightgear": self.fg is not None}
            return self._send(200, json.dumps(body).encode(), "application/json")
        if url.path == "/api/stream":
            return self._stream(parse_qs(url.query))
        return self._send(404, b"not found", "text/plain")

    def _stream(self, q: dict) -> None:
        scenario = q.get("scenario", ["rapid_9g_turn"])[0]
        if scenario not in SCENARIOS:
            return self._send(400, b"unknown scenario", "text/plain")
        protect = q.get("protect", ["1"])[0] != "0"
        try:
            speed = min(8.0, max(0.25, float(q.get("speed", ["1"])[0])))
        except ValueError:
            speed = 1.0
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        samples = []
        try:
            for s in simulate(scenario, protect, self.pilot, realtime=True, speed=speed,
                              fg=self.fg):
                samples.append(s)
                self.wfile.write(f"data: {json.dumps(asdict(s))}\n\n".encode())
                self.wfile.flush()
            summ = summarise(samples, scenario, protect, self.pilot)
            self.wfile.write(f"event: end\ndata: {json.dumps(summ)}\n\n".encode())
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass   # the browser closed the stream


def serve(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    srv = ThreadingHTTPServer((host, port), Handler)
    srv.daemon_threads = True
    return srv

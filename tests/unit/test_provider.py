import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from neuroflight.agents.provider import OpenAICompatibleProvider


class _Handler(BaseHTTPRequestHandler):
    calls: list = []
    fail_first = 0

    def do_POST(self):  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        type(self).calls.append({"auth": self.headers.get("Authorization"), "body": body})
        if len(type(self).calls) <= type(self).fail_first:
            self.send_response(503)
            self.end_headers()
            return
        out = {"choices": [{"message": {"content": '{"action": "final", "answer": "ok"}'}}],
               "usage": {"prompt_tokens": 5, "completion_tokens": 3}}
        data = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


@pytest.fixture
def server(monkeypatch):
    _Handler.calls, _Handler.fail_first = [], 0
    srv = HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("TEST_BASE", f"http://127.0.0.1:{srv.server_address[1]}/v1")
    monkeypatch.setenv("TEST_KEY", "secret")
    monkeypatch.chdir("/")  # no .env picked up
    yield srv
    srv.shutdown()


def _provider(**kw):
    return OpenAICompatibleProvider(model="m", base_url_env="TEST_BASE", key_env="TEST_KEY",
                                    retries=2, **kw)


def test_auth_scheme_and_schema_mode(server):
    p = _provider(auth_scheme="apikey")
    r = p.chat([{"role": "user", "content": "x"}], schema={"type": "object"})
    call = _Handler.calls[0]
    assert call["auth"] == "apikey secret" and r.text.startswith("{")
    assert call["body"]["response_format"]["type"] == "json_schema"
    assert call["body"]["response_format"]["json_schema"]["schema"] == {"type": "object"}
    p.chat([{"role": "user", "content": "x"}])
    assert _Handler.calls[1]["body"]["response_format"] == {"type": "json_object"}
    assert "secret" not in json.dumps(p.settings)  # key never recorded in results


def test_transient_errors_are_retried(server, monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    _Handler.fail_first = 2
    p = _provider()
    assert p.chat([{"role": "user", "content": "x"}]).completion_tokens == 3
    assert p.retry_count == 2 and len(_Handler.calls) == 3


def test_json_object_decoding_ignores_schema(server):
    p = _provider(decoding="json_object")
    p.chat([{"role": "user", "content": "x"}], schema={"type": "object"})
    assert _Handler.calls[0]["body"]["response_format"] == {"type": "json_object"}
    assert "json_object" in p.settings["decoding"]
    with pytest.raises(ValueError):
        _provider(decoding="grammar")

"""搜索的模型适配层：假的本地 Ollama 服务和假的 claude 命令，不碰真实模型。"""
import json
import subprocess
import threading
import time
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

import helpers as H
from trading_agent.evolve.search_config import load_search
from trading_agent.ops import explain as EX
from trading_agent.ops import models as MD

SCHEMA = {"type": "object"}


class Fake:
    def __init__(self):
        self.calls, self.chat = [], {"message": {"content": "{}"}, "model": "m:1", "done_reason": "stop"}
        self.tags, self.loaded, self.delay = [{"name": "m:1"}], [], 0
        fake = self

        class H_(BaseHTTPRequestHandler):
            def _send(self, obj):
                body = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
                try:
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(body)
                except OSError:
                    pass

            def do_GET(self):
                fake.calls.append((self.path, None))
                self._send({"/api/version": {"version": "x"}, "/api/tags": {"models": fake.tags},
                            "/api/ps": {"models": fake.loaded}}[self.path])

            def do_POST(self):
                fake.calls.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                if self.path == "/api/chat":
                    time.sleep(fake.delay)
                self._send(fake.chat if self.path == "/api/chat" else {})

            def log_message(self, *a):
                pass
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H_)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.cfg = replace(load_search(H.TEST_PROJECT).drafter, model="m:1", timeout_seconds=5,
                           base_url=f"http://127.0.0.1:{self.srv.server_address[1]}")


@pytest.fixture
def fake():
    f = Fake()
    yield f
    f.srv.shutdown()
    f.srv.server_close()


def test_ollama_call_shape_and_unload(fake, monkeypatch):
    monkeypatch.setenv("http_proxy", "http://127.0.0.1:1")                        # 不走代理
    monkeypatch.setattr(MD.subprocess, "Popen", lambda *a, **k: pytest.fail("服务在运行，不该再启动"))
    with MD.drafter(fake.cfg) as draft:
        assert draft("p", SCHEMA, 7) == EX.Reply("{}", "ollama:m:1")
    body = next(b for p, b in fake.calls if p == "/api/chat")
    assert body["format"] == SCHEMA and body["options"]["num_predict"] == 2000 and body["options"]["seed"] == 7
    assert "tools" not in body and body["stream"] is False
    assert fake.calls[-1] == ("/api/generate", {"model": "m:1", "keep_alive": 0})


def test_model_loaded_by_someone_else_is_left_alone(fake):
    fake.loaded = [{"name": "m:1"}]
    with MD.drafter(fake.cfg):
        pass
    assert not [p for p, _ in fake.calls if p == "/api/generate"]


def test_missing_and_cloud_models_are_refused(fake):
    for tags in ([], [{"name": "m:1", "remote_host": "https://ollama.com"}]):
        fake.tags = tags
        with pytest.raises(MD.ModelUnavailable):
            with MD.drafter(fake.cfg):
                pass
    assert not [p for p, _ in fake.calls if p == "/api/chat"]


def test_bad_replies_raise(fake):
    for chat in (b"not json", {"message": {"content": ""}}, {"message": {"content": "{"}, "done_reason": "length"}):
        fake.chat = chat
        with pytest.raises(RuntimeError):
            MD.ollama_call(fake.cfg, "p", SCHEMA, 1)
    fake.delay, fake.chat = 1.0, {}
    with pytest.raises(RuntimeError):
        MD.ollama_call(replace(fake.cfg, timeout_seconds=0.2), "p", SCHEMA, 1)


def test_started_server_is_stopped(monkeypatch):
    cfg = load_search(H.TEST_PROJECT).drafter
    real, started = subprocess.Popen, []

    def popen(cmd, **kw):
        assert cmd[1:] == ["serve"] and kw["env"]["OLLAMA_HOST"] == "127.0.0.1:11434"
        started.append(real(["sleep", "60"]))
        return started[0]
    monkeypatch.setattr(MD.shutil, "which", lambda n: "/x/ollama")
    monkeypatch.setattr(MD.subprocess, "Popen", popen)
    monkeypatch.setattr(MD, "_up", lambda c: bool(started))
    monkeypatch.setattr(MD, "_http", lambda c, path, body=None, timeout=5: {"models": [{"name": cfg.model}]})
    with pytest.raises(KeyError):
        with MD.drafter(cfg):
            assert started[0].poll() is None
            raise KeyError
    assert started[0].poll() is not None


def test_no_ollama_installed(monkeypatch):
    monkeypatch.setattr(MD, "_up", lambda c: False)
    monkeypatch.setattr(MD.shutil, "which", lambda n: None)
    with pytest.raises(MD.ModelUnavailable):
        with MD.drafter(load_search(H.TEST_PROJECT).drafter):
            pass


def test_selector_uses_claude_without_tools(monkeypatch):
    seen = {}

    def run(cmd, **kw):
        seen.update(cmd=cmd, **kw)
        return subprocess.CompletedProcess(cmd, 0, json.dumps({"result": "{}", "modelUsage": {"claude-x": {}}}), "")
    monkeypatch.setattr(EX.subprocess, "run", run)
    cfg = load_search(H.TEST_PROJECT).selector
    assert MD.selector(cfg)("提示") == EX.Reply("{}", "claude-x")
    c = seen["cmd"]
    assert c[c.index("--tools") + 1] == "" and c[c.index("--model") + 1] == cfg.model and c[-1] == "提示"
    assert seen["timeout"] == cfg.timeout_seconds and str(H.PROJECT) not in str(seen["cwd"])

"""搜索用的模型适配层：本机 Ollama 起草，claude -p 筛选。

evolve 包不碰网络也不起子进程，只接收这里给出的调用函数。两种调用都不带任何工具。
Ollama 只连回环地址，模型必须已装在本机；没开时由这里启动，用完只停自己启动的那个进程。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from typing import Callable, Iterator

from ..evolve.search_config import DrafterConfig, SelectorConfig
from .explain import Reply, claude_call

_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))     # 不走系统代理


class ModelUnavailable(RuntimeError):
    pass


def _http(cfg: DrafterConfig, path: str, body: dict | None = None, timeout: float = 5) -> dict:
    req = urllib.request.Request(cfg.base_url + path, None if body is None else json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with _OPENER.open(req, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")


def _up(cfg: DrafterConfig) -> bool:
    try:
        _http(cfg, "/api/version", timeout=2)
        return True
    except (OSError, ValueError):
        return False


def _check_local(cfg: DrafterConfig) -> None:
    for m in _http(cfg, "/api/tags").get("models") or []:
        if cfg.model in (m.get("name"), m.get("model")):
            if m.get("remote_model") or m.get("remote_host"):
                raise ModelUnavailable(f"{cfg.model} 是云端模型，不使用")
            return
    raise ModelUnavailable(f"本机没有安装模型 {cfg.model}（ollama pull 由你决定是否执行）")


def _start(cfg: DrafterConfig):
    exe = shutil.which("ollama")
    if exe is None:
        raise ModelUnavailable("找不到 ollama 程序")
    env = {**os.environ, "OLLAMA_HOST": cfg.base_url.removeprefix("http://")}
    proc = subprocess.Popen([exe, "serve"], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    end = time.monotonic() + cfg.start_timeout_seconds
    while time.monotonic() < end and proc.poll() is None:
        if _up(cfg):
            return proc
        time.sleep(0.3)
    _stop(proc)
    raise ModelUnavailable("ollama 没有在时限内就绪")


def _stop(proc) -> None:
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(5)


def ollama_call(cfg: DrafterConfig, prompt: str, schema: dict, seed: int) -> Reply:
    body = {"model": cfg.model, "stream": False, "format": schema, "messages": [{"role": "user", "content": prompt}],
            "options": {"seed": seed, "temperature": 0.8, "num_predict": cfg.max_output_tokens,
                        "num_ctx": max(8192, len(prompt) + cfg.max_output_tokens)}}
    try:
        r = _http(cfg, "/api/chat", body, timeout=cfg.timeout_seconds)
    except (OSError, ValueError) as e:                     # 含超时、连接断开、不是 JSON
        raise RuntimeError(f"ollama 调用失败：{type(e).__name__}: {e}") from None
    if r.get("done_reason") == "length":
        raise RuntimeError("ollama 的输出到了长度上限，丢弃")
    text = (r.get("message") or {}).get("content")
    if not isinstance(text, str) or not text.strip():
        raise RuntimeError("ollama 没有给出内容")
    return Reply(text, f"ollama:{r.get('model') or cfg.model}")


@contextmanager
def drafter(cfg: DrafterConfig) -> Iterator[Callable[[str, dict, int], Reply]]:
    """给出起草函数 (prompt, schema, seed)。退出时释放模型内存；服务是自己启动的就停掉。"""
    proc = None if _up(cfg) else _start(cfg)
    loaded_before = True
    try:
        try:
            _check_local(cfg)
            loaded_before = any(m.get("name") == cfg.model for m in _http(cfg, "/api/ps").get("models") or [])
        except (OSError, ValueError) as e:
            raise ModelUnavailable(f"ollama 不可用：{e}") from None
        yield lambda prompt, schema, seed: ollama_call(cfg, prompt, schema, seed)
    finally:
        if proc is not None:
            _stop(proc)
        elif not loaded_before:                            # 服务是用户开的：只卸载这次载入的模型
            try:
                _http(cfg, "/api/generate", {"model": cfg.model, "keep_alive": 0}, timeout=15)
            except (OSError, ValueError):
                pass


def selector(cfg: SelectorConfig) -> Callable[[str], Reply]:
    return lambda prompt: claude_call(prompt, model=cfg.model, timeout=cfg.timeout_seconds)

"""夜间搜索（ops --evolve-search）和 evolve --search 共用的接线：配置、模型适配、心跳和告警。"""
from __future__ import annotations

import sqlite3
import time

from ..config import Settings, parse_scope
from ..engine.config import load_engine, load_risk
from ..evolve import search
from ..evolve.config import load_evolve
from ..evolve.search_config import load_search
from ..research.config import load_research
from . import models, state
from .config import OpsConfig


def configs(settings: Settings) -> dict:
    r = settings.project_root
    return {"cfg": load_search(r), "ecfg": load_evolve(r), "rcfg": load_research(r), "risk_cfg": load_risk(r), "engine_cfg": load_engine(r)}


def run_one(settings: Settings, con: sqlite3.Connection, scope, registry, *, allow_real_data: bool, **kw) -> dict:
    c = configs(settings)
    kw.setdefault("drafter", models.drafter(c["cfg"].drafter))
    kw.setdefault("selector", models.selector(c["cfg"].selector))
    return search.run(settings, con, scope, registry, allow_real_data=allow_real_data, **c, **kw)


def run_nightly(settings: Settings, con: sqlite3.Connection, cfg: OpsConfig, *, registry, now: int | None = None, **kw) -> dict:
    out = []
    for text in cfg.scopes:
        t = int(time.time()) if now is None else now
        try:
            r = run_one(settings, con, parse_scope(text, settings), registry, allow_real_data=True, **kw)
            for w in r["warnings"]:
                state.alert(con, "WARN", w["kind"], f"{text} 搜索：{w['message']}", scope=text, now=t)
            if r["stop_reason"] == "MODEL_UNAVAILABLE":
                state.alert(con, "WARN", "EVOLVE_SEARCH_FAILED", f"{text} 筛选模型不可用，今晚没有选新的改动", scope=text, now=t)
            if r["candidates"]:
                state.alert(con, "INFO", "NEW_CANDIDATES", f"{text} 搜索得到新候选 {len(r['candidates'])} 个", scope=text,
                            detail={"candidates": r["candidates"]}, now=t)
            out.append({"scope": text, "status": r["status"], "stop_reason": r["stop_reason"], "replayed": r.get("replayed", 0),
                        "candidates": r["candidates"]})
        except Exception as e:  # noqa: BLE001 — 搜索失败不影响其他任务
            state.alert(con, "WARN", "EVOLVE_SEARCH_FAILED", f"{text} 搜索失败：{type(e).__name__}: {e}", scope=text, now=t)
            out.append({"scope": text, "status": f"ERROR:{type(e).__name__}", "stop_reason": "ERROR", "replayed": 0, "candidates": []})
    state.heartbeat(con, "evolve_search", int(time.time()) if now is None else now)
    return {"status": "DONE", "scopes": out}

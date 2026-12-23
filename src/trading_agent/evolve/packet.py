"""给提案模型的输入包：只由开发段构建，按允许列表逐字段拼出来，不含日期、价格、合约和内部标识。

向前验证段的任何数字或通过与否都不进这里。聚类代号与真实聚类的对应只留在本地。
"""
from __future__ import annotations

import json
import re
import sqlite3
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from typing import Any

from ..engine import llm
from ..research import metrics
from ..strategies.variants import allowed
from . import candidates as cands
from .aggregate import EvolveError, canon, sha
from .search_config import SearchConfig

# 第二道防线：序列化之后再扫一遍。命中说明允许列表写错了，直接报错。
LEAKS = (re.compile(r"\b(19|20)\d\d-\d\d(-\d\d)?\b"),                       # 日期
         re.compile(r"\b[A-Z]{2,4}[FGHJKMNQUVXZ](19|20)?\d\d?\b"),          # 合约代码
         re.compile(r"\b(cand|scan|pos|ord|bl|cl|ev|tr|sr)_[0-9a-f]{6,}"),  # 内部标识
         re.compile(r"\b1[4-9]\d{8}\b"))                                     # UTC epoch 秒
CODE = re.compile(r"[A-Z][A-Z_]*(:[a-z][a-z0-9_]*)?")


# ---------------------------------------------------------------- 可改的键
def _leaves(node: Any, path: str = "") -> list[tuple[str, Any]]:
    if isinstance(node, dict):
        return [x for k, v in node.items() if k != "name" for x in _leaves(v, f"{path}.{k}" if path else str(k))]
    if isinstance(node, list) and node and all(isinstance(i, dict) and "name" in i for i in node):
        return [x for i in node for x in _leaves(i, f"{path}.{i['name']}")]
    return [(path, node)]


def tunable(strategy, instrument_root: str, cfg: SearchConfig) -> dict[str, Any]:
    """白名单内、并且对这个品种真的有作用的键和现行值。"""
    read = getattr(cands._strategy_module(strategy), "read_raw_config", None)
    if read is None:
        raise EvolveError("NO_RAW_CONFIG", "这个策略没有登记可读的原始配置")
    raw = read()
    patterns = cands.evolvable_keys(strategy)
    inert = cfg.inert_keys.get(strategy.strategy_family, ())
    group = (raw.get("instruments") or {}).get(instrument_root)
    off = {s["name"] for s in raw.get("setups") or [] if isinstance(s, dict) and s.get("enabled") is False}
    out = {}
    for key, value in _leaves(raw):
        parts = key.split(".")
        if (not allowed(key, patterns) or allowed(key, inert) or (parts[0] == "groups" and group and parts[1] != group)
                or (parts[0] == "setups" and parts[1] in off)):
            continue
        out[key] = value
    return out


def normalize(current: Any, to: Any) -> Any:
    """把新值规整成与现行值相同的写法，避免 0.5 和 "0.50" 被当成两个改动。规整不了就原样返回，由校验拒绝。"""
    try:
        if isinstance(current, bool) or isinstance(to, bool):
            return to
        if isinstance(current, list):
            if not isinstance(to, list) or not all(isinstance(x, str) for x in to):
                return to
            order = {x: i for i, x in enumerate(current)}
            return sorted(set(to), key=lambda x: (order.get(x, len(order)), x))
        if isinstance(current, int) and isinstance(to, (str, float)):
            d = Decimal(str(to))
            return int(d) if d == d.to_integral_value() else to
        if isinstance(current, str) and isinstance(to, (str, int, float)):
            if Fraction(current) == Fraction(str(to)):
                return current
            return format(Decimal(str(to)).normalize(), "f")
    except (InvalidOperation, ValueError, ZeroDivisionError, OverflowError):
        pass
    return to


# ---------------------------------------------------------------- 统计
def _r(x, nd: int = 4):
    return x if x is None or isinstance(x, int) else round(float(x), nd)


def _groups(trades, days, key, kw) -> dict:
    t = metrics.group_table(trades, days, key, **kw)
    return {k: {"trades": v["trades"], "win_rate": _r(v["win_rate"], 3), "avg_r": _r(v["net_r_per_trade"], 3),
                "total_r": _r(v["net_r_total"], 2)} for k, v in t.items()}


def baseline_stats(trades: list[dict], days: list[str], buckets: tuple[str, ...], kw: dict) -> dict:
    s = metrics.summarize(trades, days, **kw)
    return {"days": s["days"], "trades": s["trades"], "days_without_trade": s["no_trade_days"], "win_rate": _r(s["win_rate"], 3),
            "net_r_per_day": _r(s["net_r_per_day"]), "daily_r_std": _r(s["daily_r_std"], 3),
            "max_drawdown_r": _r(s["max_drawdown_r"], 2),
            "by_entry_time": _groups(trades, days, lambda t: metrics._bucket(t["entry_time_utc"], buckets), kw),
            "by_side": _groups(trades, days, lambda t: t["side"], kw),
            "by_label": _groups(trades, days, lambda t: t["metadata"].get("label"), kw),
            "by_target_rule": _groups(trades, days, lambda t: t["metadata"].get("target_rule"), kw),
            "by_exit": _groups(trades, days, lambda t: t["exit_reason"], kw)}


def _cluster(ref: str, c: dict, cfg: SearchConfig) -> dict:
    code = lambda x: x if x and CODE.fullmatch(x) else None          # noqa: E731 — 只放行代码样式的文字
    return {"ref": ref, "mechanism": code(c["mechanism"]), "reason": code(c["reason"]),
            "note": cfg.mechanism_notes.get(c["mechanism"]), "days": len(c["days"]), "occurrences": c["occurrences"],
            "counter_share": _r(c["counter_share"], 3), "entry_time": dict(c["bucket"]["counts"])}


def dev_view(dev: dict | None) -> dict | None:
    """一次尝试给模型看的部分：只有开发段。"""
    return None if dev is None else {k: _r(dev.get(k)) for k in (
        "mean_diff_per_day", "lower_bound", "candidate_trades", "base_trades", "candidate_max_drawdown", "base_max_drawdown")}


# ---------------------------------------------------------------- 组装
def build(*, family: str, timeframe: str, keys: dict[str, Any], clusters: list[dict], stats: dict, tried: list[dict],
          rejected: list[dict], cfg: SearchConfig) -> tuple[dict, dict[str, str]]:
    """返回（输入包，聚类代号 → cluster_id）。tried 由旧到新，每项含 key、to、track、dev。"""
    notes = cfg.key_notes.get(family, {})
    refs = {f"C{i}": c for i, c in enumerate(clusters, 1)}
    body = {
        "strategy": family, "timeframe": timeframe,
        "tunable": [{"key": k, "current": v, "note": notes.get(k)} for k, v in sorted(keys.items())],
        "clusters": [_cluster(r, c, cfg) for r, c in refs.items()], "baseline": stats,
        "tried": [{"key": t["key"], "to": t["to"], "eval_track": t["track"], "result": dev_view(t.get("dev"))} for t in tried],
        "rejected": [{"key": r["key"], "to": r["to"], "reason": r["reason"]} for r in rejected[-30:]]}
    trim(body, cfg.packet_max_tokens)
    assert_clean(body)
    return body, {r: c["cluster_id"] for r, c in refs.items()}


def trim(body: dict, limit: int) -> None:
    """超出上限时先裁分列、再裁旧提案、最后裁最早的尝试明细（键和值保留，防止重复提案）。"""
    over = lambda: llm.estimate_tokens(body) > limit                 # noqa: E731
    for k in ("by_target_rule", "by_exit", "by_side"):
        if over():
            body["baseline"].pop(k, None)
    if over():
        body["rejected"] = []
    for t in body["tried"]:
        if not over():
            return
        t.pop("result", None)
    if over():
        raise EvolveError("PACKET_TOO_LARGE", f"输入包裁剪后仍超过 {limit} token")


def assert_clean(body: dict) -> None:
    text = canon(body)
    for pat in LEAKS:
        m = pat.search(text)
        if m:
            raise EvolveError("PACKET_LEAK", f"输入包里出现了不该有的内容：{m.group(0)}")


def packet_id(body: dict, scope_text: str, dev_sha: str, baseline_id: str) -> str:
    return "pkt_" + sha([scope_text, baseline_id, dev_sha, body])[:16]


def store(con: sqlite3.Connection, pid: str, scope_text: str, baseline_id: str, dev_sha: str, body: dict,
          refs: dict[str, str], now: int) -> None:
    with con:
        con.execute("INSERT OR IGNORE INTO search_packets VALUES (?,?,?,?,?,?,?)",
                    (pid, scope_text, baseline_id, dev_sha, canon(body), canon(refs), now))


def text(body: dict) -> str:
    return json.dumps(body, ensure_ascii=False, separators=(",", ":"))

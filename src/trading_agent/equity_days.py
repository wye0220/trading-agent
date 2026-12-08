"""股票类品种（SPY、QQQ）的交易日状态。

期货的 days.refresh 要按换月规则找实际合约，股票没有合约链，所以另算；口径与期货一致
（来源、应有根数、实有根数、缺口、完整、进行中、来源质量降级），合约标识就是代码。
不写 rth_days、reference_levels，不生成 1 小时线。只调用 days、context、sessions 的只读函数，不改它们
（它们在基线代码摘要里）。
"""
from __future__ import annotations

import sqlite3
from datetime import date

from . import context, days as fut_days, sessions
from .config import Settings


def is_equity_root(settings: Settings, root: str) -> bool:
    inst = settings.instruments.get(root)
    return inst is not None and (settings.roll_rules.get(inst.roll_rule_version) or {}).get("kind") == "none"


def refresh_day(con: sqlite3.Connection, settings: Settings, root: str, day_s: str):
    day = date.fromisoformat(day_s)
    if not sessions.is_trading_day(day):
        return
    inst = settings.instrument(root)
    cid = root
    avail = {r[0] for r in con.execute(
        "SELECT DISTINCT source FROM bars WHERE contract_id=? AND timeframe='5m' AND trading_day=? AND session_type='RTH'",
        (cid, day_s))}
    source = fut_days.pick_source(avail, settings.source_priority)
    ph = ",".join("?" * len(fut_days.DAY_CATEGORIES))
    con.execute(f"DELETE FROM data_anomalies WHERE instrument_root=? AND trading_day=? AND category IN ({ph})",
                (root, day_s, *fut_days.DAY_CATEGORIES))
    expected = sessions.expected_rth_slots(day)
    present, fixture = set(), 0
    if source:
        for r in context.visible_bars(con, source, cid, "5m", fut_days.FAR_FUTURE, trading_day=day_s, session_type="RTH"):
            present.add(r["bar_start_utc"])
            fixture |= r["fixture"]
    missing = [s for s in expected if s not in present]
    # 最后一根之后的缺失：该来源在当日 RTH 收盘之后还有数据才是真缺口，否则这一天还在进行中
    in_progress = False
    if source and present and missing and missing[-1] > max(present):
        later = con.execute("SELECT 1 FROM bars WHERE source=? AND instrument_root=? AND bar_start_utc>=? LIMIT 1",
                            (source, root, sessions.rth_bounds(day)[1])).fetchone()
        in_progress = later is None
    counted = [s for s in missing if s < max(present)] if in_progress else missing
    gaps = fut_days._ranges(counted) if source else []
    for a, b in gaps:
        fut_days._anomaly(con, "UNEXPECTED_GAP", source, root, cid, "5m", a, b, day_s, f"缺 {(b - a) // 300} 根 5 分钟线")
    degraded = 0
    if source:
        row = con.execute("SELECT condition FROM day_quality WHERE source=? AND day=?", (source, day_s)).fetchone()
        degraded = int(bool(row) and row[0] != "available")
    complete = int(bool(source) and not missing)
    reason = None if complete else ("NO_DATA" if not source else "UNEXPECTED_GAP" if gaps else "DAY_IN_PROGRESS")
    con.execute(
        "INSERT OR REPLACE INTO trading_days (instrument_root, trading_day, contract_id, roll_rule_version, source,"
        " rth_expected, rth_present, gap_count, thin_count, wrong_contract, degraded, early_close, complete, reason,"
        " fixture) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (root, day_s, cid, inst.roll_rule_version, source, len(expected), len(present), len(gaps), 0, 0,
         degraded, int(sessions.is_early_close(day)), complete, reason, int(fixture)))


def refresh(con: sqlite3.Connection, settings: Settings, keys: set[tuple[str, str]]):
    """重算受影响的 (代码, 交易日) 及其前一个交易日（它末尾的缺失是否真缺口取决于之后有没有数据）。"""
    todo = set(keys)
    for root, d in list(keys):
        p = sessions.prev_trading_day(date.fromisoformat(d)).isoformat()
        if context.day_row(con, root, p) is not None:
            todo.add((root, p))
    for root, d in sorted(todo):
        refresh_day(con, settings, root, d)
    con.commit()

"""知识库规则的输入：由 Python 从决策时点已可见的 5 分钟线和人工成交账本算出。

只供人工轨的计划预检使用（提醒），不进入策略、引擎、研究、基线、聚合或评测。只读，不写库。
每个输入有固定定义；算不出时为 None（缺失），不猜测，也不用替代量。

K 线类输入（期货品种，当日来源 + 当日实际合约，取 t 时已收线、已可见的最高 revision）：
- bars_below_ema_last10 / bars_above_ema_last10：最近 10 根收盘严格低于／高于该根 EMA20 的根数，等于不计。
- time_et_minutes：t 的美东分钟数（0–1439），只依赖时钟。
- position_in_day_range：(最新收盘 − 当日 RTH 低) ÷ (当日 RTH 高 − 低)，截到 0–1。
- in_tight_trading_range：最近 N 根 RTH K 线总高度 ≤ k × ADR10。N 是 PARAMETER_TO_TEST，k 取自 KU-NTC-RG-006。
账本类输入：
- stops_same_direction_today：同账户、同交易日、同品种根、同仓位方向，t 之前以止损出场的平仓笔数（未隔离）。
- new_second_entry_setup：策略状态可用时，是否有与计划同向、仍在有效期内、标签 H2／L2 的信号。
- prev_month_net_r：人工成交没有 R，恒为 None；不用美元盈亏代替。
"""
from __future__ import annotations

import sqlite3
from fractions import Fraction
from typing import Any

from .. import context, contracts, features, sessions
from ..strategies.base import FIXED_SCALE

LOOKBACK_BARS = 120          # 与扫描一致：含 ETH 的同一实际合约 K 线，够 EMA20 预热和最近 10 根计数
EMA_COUNT_BARS = 10
SECOND_ENTRY_LABELS = {"LONG": "H2", "SHORT": "L2"}

BAR_INPUTS = ("bars_below_ema_last10", "bars_above_ema_last10", "position_in_day_range", "in_tight_trading_range")
ALL_INPUTS = (*BAR_INPUTS, "time_et_minutes", "stops_same_direction_today", "new_second_entry_setup",
              "prev_month_net_r")


def time_et_minutes(now_utc: int) -> int:
    t = sessions.et(now_utc)
    return t.hour * 60 + t.minute


def bar_inputs(con: sqlite3.Connection, settings, root: str, now_utc: int, *, max_age_bars: int,
               tight_bars: int, tight_adr_fraction: float) -> tuple[dict, dict]:
    """K 线类输入及其依据。返回 (inputs, evidence)；任何一项算不出时为 None，evidence 写原因。"""
    out: dict[str, Any] = {k: None for k in BAR_INPUTS}
    ev: dict[str, Any] = {}
    day = sessions.trading_day_at(now_utc)
    if day is None:
        ev["why"] = "不在任何交易日内"
        return out, ev
    day_s = day.isoformat()
    cid = contracts.active_contract(settings.instrument(root), day, settings.roll_rules)
    row = context.day_row(con, root, day_s)
    source = row["source"] if row is not None else None
    if source is None:
        # 盘前还没有 RTH K 线，日状态里没有来源：按同一优先级，从当日此刻已可见的 5 分钟线（含 ETH）里选
        from ..days import pick_source
        avail = {r[0] for r in con.execute(
            "SELECT DISTINCT source FROM bars WHERE contract_id=? AND timeframe='5m' AND trading_day=?"
            " AND bar_end_utc<=? AND available_at_utc<=?", (cid, day_s, now_utc, now_utc))}
        source = pick_source(avail, settings.source_priority)
    if source is None:
        ev["why"] = "当日没有行情来源"
        return out, ev
    ev.update(source=source, contract_id=cid)
    rows = context.visible_bars(con, source, cid, "5m", now_utc, limit=LOOKBACK_BARS, newest_first=True)[::-1]
    if not rows:
        ev["why"] = "没有可见的 5 分钟线"
        return out, ev
    last = rows[-1]
    ev["last_bar_end_utc"] = sessions.iso(last["bar_end_utc"])
    if now_utc - last["bar_end_utc"] > max_age_bars * 300 + 300:
        ev["why"] = f"行情过期：最近一根收线于 {(now_utc - last['bar_end_utc']) // 60} 分钟前"
        return out, ev

    # 均线一侧的根数
    closes = [r["close"] for r in rows]
    emas = features.ema_series(closes)
    tail = list(zip(closes[-EMA_COUNT_BARS:], emas[-EMA_COUNT_BARS:]))
    if len(tail) == EMA_COUNT_BARS and all(e is not None for _, e in tail):
        out["bars_below_ema_last10"] = sum(1 for c, e in tail if c * FIXED_SCALE < e)
        out["bars_above_ema_last10"] = sum(1 for c, e in tail if c * FIXED_SCALE > e)
    else:
        ev["ema"] = f"EMA20 未就绪：可见 K 线 {len(rows)} 根"

    # 当日 RTH 区间位置与紧凑区间
    rth = context.visible_bars(con, source, cid, "5m", now_utc, trading_day=day_s, session_type="RTH")
    ev["rth_bars"] = len(rth)
    if rth:
        hi, lo = max(r["high"] for r in rth), min(r["low"] for r in rth)
        ev.update(rth_high_ticks=hi, rth_low_ticks=lo, last_close_ticks=last["close"])
        if hi > lo:
            pos = Fraction(last["close"] - lo, hi - lo)
            out["position_in_day_range"] = round(float(min(max(pos, Fraction(0)), Fraction(1))), 4)
    if len(rth) >= tight_bars:
        adr = features.adr(context.rth_day_ranges_asof(con, settings, root, now_utc, features.ADR_LOOKBACK_DAYS))
        w = rth[-tight_bars:]
        height = max(r["high"] for r in w) - min(r["low"] for r in w)
        ev["tight_range_height_ticks"] = height
        if adr is None:
            ev["adr"] = "ADR10 不可用"
        else:
            ev["adr10_ticks"] = round(float(adr.value_ticks), 2)
            out["in_tight_trading_range"] = height <= Fraction(str(tight_adr_fraction)) * adr.value_ticks
    return out, ev


def stops_same_direction_today(con: sqlite3.Connection, settings, account_id: str, root: str, side: str,
                               now_utc: int) -> int:
    from ..manual.common import instrument_of
    day = sessions.trading_day_at(now_utc)
    if day is None:
        return 0
    rows = con.execute(
        "SELECT contract_id FROM manual_trades WHERE account_id=? AND trading_day=? AND effect='CLOSE'"
        " AND exit_kind='STOP' AND quarantined=0 AND side=? AND executed_at_utc<=?",
        (account_id, day.isoformat(), side, now_utc)).fetchall()
    n = 0
    for r in rows:
        try:
            if instrument_of(settings, r["contract_id"]).root == root:
                n += 1
        except Exception:           # 无法解析的合约不计入，保守
            continue
    return n


def new_second_entry_setup(side: str, alignment: str | None, label: str | None, strategy_available: bool) -> bool | None:
    """策略一致性的结果推出：ALIGNED 且标签是同向的 H2／L2 为真；策略可用但不满足为假；不可用为 None。"""
    if not strategy_available:
        return None
    return alignment == "ALIGNED" and label == SECOND_ENTRY_LABELS.get(side)


def compute(con: sqlite3.Connection, settings, *, account_id: str, root: str, side: str, now_utc: int,
            equity: bool, strategy_available: bool, alignment: str | None, label: str | None,
            max_age_bars: int, tight_bars: int, tight_adr_fraction: float) -> tuple[dict, dict]:
    """全部输入（缺失为 None）及其依据。股票类品种没有 5 分钟行情和正式策略：K 线类和二次入场都缺失。"""
    if equity:
        bars, ev = {k: None for k in BAR_INPUTS}, {"why": "股票类品种没有 5 分钟行情，知识库输入不计算"}
    else:
        bars, ev = bar_inputs(con, settings, root, now_utc, max_age_bars=max_age_bars, tight_bars=tight_bars,
                              tight_adr_fraction=tight_adr_fraction)
    out = {
        **bars,
        "time_et_minutes": time_et_minutes(now_utc),
        "stops_same_direction_today": stops_same_direction_today(con, settings, account_id, root, side, now_utc),
        "new_second_entry_setup": None if equity else new_second_entry_setup(side, alignment, label, strategy_available),
        "prev_month_net_r": None,
    }
    return out, ev

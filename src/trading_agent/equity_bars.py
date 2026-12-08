"""股票类品种（SPY、QQQ）5 分钟线的只读采集：Alpaca 行情接口的 IEX 实时数据，来源 alpaca_iex。

用户决定（2026-12-08）：IEX 实时、只取 RTH、从实时放行首日（2026-11-24）起回补、挂在盘中定时任务上。
- 只取在实时放行窗口（config/live_data.yaml）里登记的股票类品种；其他代码不请求。
- 只保留 RTH、取数时已收线的 K 线；可用时点是真实取数时刻。
- IEX 有中间价成交，价格可能是半分：按 0.01 四舍五入（0.005 进位）后写入并计数（沿用 Alpaca 成交导入的取整做法）。
- 写成数据合同 CSV（<data_root>/alpaca_iex/<代码>/<代码>/<交易日>.csv），内容不变不重复写，变化追加为新行（导入后成为新 revision）。
- 失败时不写任何行，记一条 WARN 告警。只供人工轨，不进策略、研究、基线和评测。
"""
from __future__ import annotations

import sqlite3
import time
from datetime import datetime, time as dtime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from . import live_window, sessions
from .collect import _append, _existing, _norm
from .config import Settings
from .equity_days import is_equity_root
from .sources.alpaca_bars import SIZE, SOURCE, fetch
from .sources.alpaca_rest import AlpacaError

TF = "5m"
ALERT_KIND = "EQUITY_BARS_FETCH_FAILED"
CENT = Decimal("0.01")


def csv_path(settings: Settings, root: str, day: str) -> Path:
    return settings.data_root / SOURCE / root / root / f"{day}.csv"


def roots(settings: Settings, lw) -> list[str]:
    """放行窗口里登记的股票类品种。"""
    return sorted(r for r in lw.from_day if is_equity_root(settings, r))


def _start_day(con: sqlite3.Connection, root: str, from_day: str) -> str:
    r = con.execute("SELECT MAX(trading_day) FROM bars WHERE source=? AND contract_id=? AND timeframe=?",
                    (SOURCE, root, TF)).fetchone()
    last = r[0] if r and r[0] else None
    return max(last or from_day, from_day)


def _round(text: str) -> tuple[str, bool]:
    d = Decimal(str(text))
    q = d.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(q, "f"), q != d


def _fail(con, code: str, message: str, now: int) -> dict:
    from .ops import state
    state.alert(con, "WARN", ALERT_KIND, f"SPY/QQQ 5 分钟线采集失败：{code} {message}".strip(),
                scope=f"equity:{SOURCE}", detail={"code": code}, now=now)
    return {"ok": False, "source": SOURCE, "error": code, "message": message, "rows_written": 0, "files": []}


def collect(settings: Settings, con: sqlite3.Connection, *, transport=None, now: int | None = None,
            ingest: bool = True, env: dict | None = None) -> dict:
    """取一轮。transport 缺省时用 Alpaca 凭证建只读传输层；没有凭证记 CREDENTIALS_MISSING。"""
    from .ingest import new_run_id
    from .pipeline import run_ingest
    now = int(time.time()) if now is None else now
    lw = live_window.effective(con, settings.project_root)
    todo = roots(settings, lw)
    if not todo or SOURCE not in lw.sources:
        return {"ok": False, "source": SOURCE, "status": "NOT_CONFIGURED", "rows_written": 0, "files": []}
    if transport is None:
        from .sources import alpaca_rest
        cred = alpaca_rest.credentials(settings.project_root, env, settings.data_root / "secrets")
        if cred is None:
            return _fail(con, "CREDENTIALS_MISSING", "没有 Alpaca 凭证（环境变量、<data_root>/secrets/alpaca.env 或项目根 .env）", now)
        transport = alpaca_rest.RestTransport(*cred)
    starts = {r: _start_day(con, r, lw.starts(r)) for r in todo}
    first = min(starts.values())
    start_utc = sessions.ts(datetime.combine(datetime.fromisoformat(first).date(), dtime(0), sessions.NY))
    try:
        got, fetched = fetch(transport, todo, start_utc, now)
    except AlpacaError as e:
        msg = str(e)
        code = next((c for c in ("BAD_RESPONSE", "PAGE_LIMIT") if c in msg), "FETCH_FAILED")
        return _fail(con, code, msg[:200], now)
    fetched = max(int(fetched or now), now)
    cut = settings.dev_visible_through.isoformat() if settings.dev_visible_through else None
    stats = {"bars_seen": 0, "outside": 0, "unclosed": 0, "not_live": 0, "existing": 0, "new_bars": 0,
             "revisions": 0, "rounded_prices": 0, "ignored_symbols": 0}
    per_file: dict[Path, list[list[str]]] = {}
    cache: dict[Path, dict] = {}
    for sym, rows in sorted(got.items()):
        if sym not in todo:
            stats["ignored_symbols"] += 1
            continue
        for b in rows:
            s = b["start"]
            stats["bars_seen"] += 1
            d, sess = sessions.classify(s)
            if d is None or sess != "RTH":
                stats["outside"] += 1
                continue
            if s + SIZE > now:
                stats["unclosed"] += 1
                continue
            ds = d.isoformat()
            if not lw.allows(SOURCE, sym, ds) or (cut and ds <= cut):
                stats["not_live"] += 1
                continue
            prices = []
            for k in ("open", "high", "low", "close"):
                v, rounded = _round(b[k])
                stats["rounded_prices"] += rounded
                prices.append(v)
            content = tuple(_norm(v) for v in prices) + (_norm(b["volume"]),)
            path = csv_path(settings, sym, ds)
            if path not in cache:
                cache[path] = _existing(path)
            key = (TF, sessions.iso(s))
            prev = cache[path].get(key)
            if prev == content:
                stats["existing"] += 1
                continue
            stats["revisions" if prev is not None else "new_bars"] += 1
            cache[path][key] = content
            per_file.setdefault(path, []).append([sym, sym, TF, sessions.iso(s), *content, SOURCE,
                                                  sessions.iso(s + SIZE), sessions.iso(fetched)])
    for path, rows in sorted(per_file.items()):
        _append(path, rows)
    written = sum(len(v) for v in per_file.values())
    out = {"ok": True, "source": SOURCE, "symbols": todo, "from_day": first, **stats, "rows_written": written,
           "files": [str(p.relative_to(settings.data_root)) for p in sorted(per_file)]}
    if ingest and written:
        out["ingest"] = run_ingest(settings, con, run_id=new_run_id("alp"), kind="collect", write_report=False)
    return out

"""Alpaca 行情接口的 IEX 5 分钟线（只读）。只组参数、翻页和解析；网络请求在 alpaca_rest 的那一处 GET 里。

IEX 不是全市场（SIP）数据：价格接近，高低点和成交量与全市场略有差异。用户决定（2026-12-08）用它，
因为免费账户的 SIP 最近 15 分钟不可取。
"""
from __future__ import annotations

from datetime import datetime, timezone

from .alpaca_rest import AlpacaError

SOURCE = "alpaca_iex"
SIZE = 300
MAX_PAGES = 50


def _iso(epoch: int) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _epoch(text: str) -> int:
    return int(datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp())


def parse(payload) -> dict[str, list[dict]]:
    """一页返回 → {代码: [{start, open, high, low, close, volume}]}。价格保留原始文本，取整由调用方做。"""
    if not isinstance(payload, dict) or not isinstance(payload.get("bars") or {}, dict):
        raise AlpacaError("Alpaca K 线返回无法解析：BAD_RESPONSE")
    out: dict[str, list[dict]] = {}
    for sym, rows in (payload.get("bars") or {}).items():
        for r in rows or []:
            try:
                t = _epoch(r["t"])
                if t % SIZE:
                    raise ValueError("没有对齐到 5 分钟")
                out.setdefault(str(sym), []).append(
                    {"start": t, "open": str(r["o"]), "high": str(r["h"]), "low": str(r["l"]), "close": str(r["c"]),
                     "volume": str(int(r.get("v") or 0))})
            except (KeyError, ValueError, TypeError) as e:
                raise AlpacaError(f"Alpaca K 线返回无法解析：BAD_RESPONSE（{type(e).__name__}）") from None
    return out


def fetch(transport, symbols: list[str], start_utc: int, end_utc: int, max_pages: int = MAX_PAGES):
    """取 [start, end) 的 5 分钟线，按 next_page_token 翻页。返回 ({代码: [行]}, 最后一页的取数时刻)。"""
    out: dict[str, dict[int, dict]] = {}
    token, fetched = None, None
    for _ in range(max_pages):
        payload, fetched = transport.get("stock_bars", {"symbols": ",".join(symbols), "start": _iso(start_utc),
                                                        "end": _iso(end_utc), "page_token": token})
        for sym, rows in parse(payload).items():
            for r in rows:
                out.setdefault(sym, {})[r["start"]] = r
        token = payload.get("next_page_token")
        if not token:
            break
    else:
        raise AlpacaError(f"Alpaca K 线翻页超过 {max_pages} 页：PAGE_LIMIT")
    return {s: [rows[t] for t in sorted(rows)] for s, rows in out.items()}, fetched

"""SPY、QQQ 的 IEX 5 分钟线（alpaca_iex）：只读采集、导入、交易日状态、知识库输入。假传输层，不连网络。"""
import json
import re
from datetime import date

import pytest

import helpers as H
import manual_helpers as M
from conftest import Env
from trading_agent import equity_bars as EB, live_window as LW, sessions
from trading_agent.sources import alpaca_bars as AB
from trading_agent.sources.alpaca_rest import AlpacaError
from trading_agent.knowledge import inputs as KI
from trading_agent.manual import plans

CUT = date(2025, 11, 19)
FROM = date(2025, 11, 20)                       # 放行首日
DAYS = [date(2025, 11, 20), date(2025, 11, 21), date(2025, 11, 24)]
TODAY = date(2025, 11, 25)


def iso(t):
    return sessions.iso(t)


def ab(t, p, v=100):
    return {"t": iso(t), "o": p, "h": p + 0.5, "l": p - 0.5, "c": p, "v": v, "n": 5, "vw": p}


def day_bars(day, price=600.0, step=0.0):
    return [ab(s, price + i * step) for i, s in enumerate(sessions.expected_rth_slots(day))]


class FakeData:
    """按请求的时间范围返回 K 线，每页 page 根，用 next_page_token 翻页。"""

    def __init__(self, bars, at, page=200, error=None, payload=None):
        self.bars, self.at, self.page, self.error, self.payload = bars, at, page, error, payload
        self.calls = []

    def get(self, name, params=None):
        self.calls.append((name, dict(params or {})))
        if self.error:
            raise self.error
        if self.payload is not None:
            return self.payload, self.at
        lo, hi = sessions.parse_utc(params["start"]), sessions.parse_utc(params["end"])
        syms = params["symbols"].split(",")
        rows = [(s, b) for s in sorted(self.bars) if s in syms or s == "IWM" for b in self.bars[s]
                if lo <= sessions.parse_utc(b["t"]) < hi]
        off = int(params.get("page_token") or 0)
        chunk = rows[off:off + self.page]
        out = {}
        for s, b in chunk:
            out.setdefault(s, []).append(b)
        nxt = str(off + self.page) if off + self.page < len(rows) else None
        return {"bars": out, "next_page_token": nxt}, self.at


@pytest.fixture
def eenv(tmp_path, monkeypatch):
    monkeypatch.setattr(LW, "load", lambda root: LW.parse(
        {"sources": ["alpaca_iex"], "from_day": {"SPY": FROM.isoformat(), "QQQ": FROM.isoformat()}}))
    e = Env(tmp_path, dev_visible_through=CUT)
    yield e
    e.con.close()


def collect(e, fake, now):
    return EB.collect(e.settings, e.con, transport=fake, now=now)


def full_history(today_bars=()):
    bars = {"SPY": [], "QQQ": []}
    for d in DAYS:
        bars["SPY"] += day_bars(d, 650.0)
        bars["QQQ"] += day_bars(d, 600.0)
    bars["QQQ"] += list(today_bars)
    return bars


# ---------------------------------------------------------------- 采集
def test_collect_rth_closed_bars_with_paging(eenv):
    o = sessions.rth_bounds(TODAY)[0]
    today = [ab(H.et(TODAY, 8, 0), 600.0)] + [ab(o + 300 * i, 600.0) for i in range(13)]   # 盘前 1 根 + 09:30–10:30
    now = o + 12 * 300 + 30                                   # 10:30:30：10:30 那根没走完
    fake = FakeData(full_history(today), now + 2, page=100)
    r = collect(eenv, fake, now)
    assert r["ok"] and r["symbols"] == ["QQQ", "SPY"] and r["from_day"] == FROM.isoformat()
    assert r["new_bars"] == 78 * 3 * 2 + 12 and r["outside"] == 1 and r["unclosed"] == 1
    assert len(fake.calls) > 1 and all(c[0] == "stock_bars" for c in fake.calls)              # 翻页
    first = fake.calls[0][1]
    assert first["symbols"] == "QQQ,SPY" and sessions.parse_utc(first["start"]) == H.et(FROM, 0)
    row = eenv.con.execute("SELECT source, contract_id, session_type, available_at_utc, available_at_estimated FROM bars"
                           " WHERE contract_id='QQQ' ORDER BY bar_start_utc DESC LIMIT 1").fetchone()
    assert tuple(row) == ("alpaca_iex", "QQQ", "RTH", now + 2, 0)
    td = eenv.con.execute("SELECT source, contract_id, complete, reason, rth_present FROM trading_days"
                          " WHERE instrument_root='QQQ' ORDER BY trading_day").fetchall()
    assert [tuple(t) for t in td[:3]] == [("alpaca_iex", "QQQ", 1, None, 78)] * 3
    assert tuple(td[3]) == ("alpaca_iex", "QQQ", 0, "DAY_IN_PROGRESS", 12)
    assert eenv.con.execute("SELECT COUNT(*) FROM bars WHERE contract_id IN ('QQQ','SPY') AND derived=1").fetchone()[0] == 0
    assert eenv.con.execute("SELECT COUNT(*) FROM reference_levels WHERE instrument_root IN ('QQQ','SPY')").fetchone()[0] == 0
    assert eenv.con.execute("SELECT COUNT(*) FROM bars WHERE session_type<>'RTH' AND contract_id='QQQ'").fetchone()[0] == 0
    # 第二轮：从库里最后一个交易日起取；内容相同不重复写
    fake2 = FakeData(full_history(today), now + 10)
    r2 = collect(eenv, fake2, now)
    assert sessions.parse_utc(fake2.calls[0][1]["start"]) == H.et(DAYS[2], 0)     # SPY 最后一天是 11-24，取两只中较早的
    assert r2["new_bars"] == 0 and r2["existing"] == 78 * 2 + 12 and r2["rows_written"] == 0


def test_half_cent_rounded_and_revision_on_change(eenv):
    o = sessions.rth_bounds(TODAY)[0]
    bar = {"t": iso(o), "o": 600.125, "h": 600.5, "l": 599.995, "c": 600.0, "v": 10}
    now = o + 600
    r = collect(eenv, FakeData({"QQQ": [bar], "SPY": []}, now), now)
    assert r["rounded_prices"] == 2 and r["new_bars"] == 1
    got = eenv.con.execute("SELECT open, low FROM bars WHERE contract_id='QQQ'").fetchone()
    assert tuple(got) == (60013, 60000)                                   # 600.13、600.00（0.005 进位）
    r2 = collect(eenv, FakeData({"QQQ": [{**bar, "v": 25}], "SPY": []}, now + 300), now + 300)
    assert r2["revisions"] == 1
    revs = eenv.con.execute("SELECT revision, volume, available_at_utc FROM bars WHERE contract_id='QQQ' ORDER BY revision").fetchall()
    assert [tuple(x) for x in revs] == [(1, 10, now), (2, 25, now + 300)]


def test_unregistered_symbol_ignored_and_not_configured(eenv, monkeypatch):
    o = sessions.rth_bounds(TODAY)[0]
    now = o + 600
    r = collect(eenv, FakeData({"QQQ": [ab(o, 600.0)], "SPY": [], "IWM": [ab(o, 200.0)]}, now), now)
    assert r["ignored_symbols"] == 1
    assert eenv.con.execute("SELECT COUNT(*) FROM bars WHERE instrument_root='IWM' OR contract_id='IWM'").fetchone()[0] == 0
    monkeypatch.setattr(LW, "load", lambda root: LW.parse({"sources": ["tvfeed"], "from_day": {"ES": FROM.isoformat()}}))
    fake = FakeData({}, now)
    assert collect(eenv, fake, now)["status"] == "NOT_CONFIGURED" and fake.calls == []


def test_before_from_day_not_written(eenv):
    d = date(2025, 11, 19)                                                 # 放行首日之前（也是截止日）
    now = sessions.rth_bounds(TODAY)[0] + 600
    r = collect(eenv, FakeData({}, now, payload={"bars": {"QQQ": day_bars(d)}}), now)       # 返回里多了首日之前的线
    assert r["not_live"] == 78 and r["rows_written"] == 0


@pytest.mark.parametrize("fake,code", [
    (FakeData({}, 0, error=AlpacaError("Alpaca 读取失败（stock_bars）：HTTPError")), "FETCH_FAILED"),
    (FakeData({}, 0, payload={"bars": {"QQQ": [{"t": "bad"}]}}), "BAD_RESPONSE"),
    (FakeData({}, 0, payload=["not", "a", "dict"]), "BAD_RESPONSE"),
])
def test_failures_write_nothing_and_alert(eenv, fake, code):
    now = sessions.rth_bounds(TODAY)[0] + 600
    r = collect(eenv, fake, now)
    assert not r["ok"] and r["error"] == code and r["rows_written"] == 0
    assert eenv.con.execute("SELECT COUNT(*) FROM bars").fetchone()[0] == 0
    a = eenv.con.execute("SELECT level, kind FROM alerts ORDER BY rowid DESC LIMIT 1").fetchone()
    assert tuple(a) == ("WARN", "EQUITY_BARS_FETCH_FAILED")


def test_no_credentials(eenv):
    r = EB.collect(eenv.settings, eenv.con, now=sessions.rth_bounds(TODAY)[0] + 600, env={})
    assert r["error"] == "CREDENTIALS_MISSING" and r["rows_written"] == 0
    assert "没有 Alpaca 凭证" in r["message"]


def test_page_limit():
    class Endless:
        def get(self, name, params=None):
            return {"bars": {}, "next_page_token": "x"}, 1
    with pytest.raises(AlpacaError, match="PAGE_LIMIT"):
        AB.fetch(Endless(), ["QQQ"], 0, 600, max_pages=3)


def test_gap_marked_after_day_ends(eenv):
    d0, d1 = DAYS[0], DAYS[1]
    skip = H.et(d0, 10, 0)
    bars = {"QQQ": [b for b in day_bars(d0) if sessions.parse_utc(b["t"]) != skip] + day_bars(d1), "SPY": []}
    now = sessions.rth_bounds(d1)[1] + 600
    collect(eenv, FakeData(bars, now), now)
    td = eenv.con.execute("SELECT complete, reason, gap_count FROM trading_days WHERE instrument_root='QQQ'"
                          " AND trading_day=?", (d0.isoformat(),)).fetchone()
    assert tuple(td) == (0, "UNEXPECTED_GAP", 1)


# ---------------------------------------------------------------- 导入
def test_csv_equity_contract_must_be_code(tmp_path):
    e = Env(tmp_path)
    try:
        s = sessions.rth_bounds(TODAY)[0]
        H.write_csv(e.root / "x" / "qqq.csv", [H.bar(s, 600, root="QQQ", contract="QQQZ5", source="alpaca_iex"),
                                                H.bar(s + 300, 600, root="QQQ", contract="QQQ", source="alpaca_iex")])
        e.ingest()
        assert e.con.execute("SELECT COUNT(*) FROM bars WHERE instrument_root='QQQ'").fetchone()[0] == 1
        assert e.con.execute("SELECT COUNT(*) FROM data_anomalies WHERE category='BAD_ROW'").fetchone()[0] == 1
    finally:
        e.con.close()


def _snapshot(con, root):
    q = {"td": f"SELECT * FROM trading_days WHERE instrument_root='{root}' ORDER BY trading_day",
         "rl": f"SELECT instrument_root, trading_day, contract_id, source, pdh, pdl, prev_rth_close, onh, onl FROM reference_levels"
               f" WHERE instrument_root='{root}' ORDER BY trading_day",
         "der": f"SELECT source, contract_id, timeframe, bar_start_utc, open, high, low, close, volume FROM bars"
                f" WHERE instrument_root='{root}' AND derived=1 ORDER BY 1,2,3,4",
         "an": f"SELECT category, trading_day, detail FROM data_anomalies WHERE instrument_root='{root}' ORDER BY 1,2,3"}
    return {k: [tuple(r) for r in con.execute(v)] for k, v in q.items()}


def test_mixed_ingest_leaves_futures_unchanged(tmp_path):
    es = H.eth_bars(TODAY) + H.rth_bars(TODAY) + H.rth_bars(DAYS[2])
    qqq = [H.bar(s, 600, root="QQQ", contract="QQQ", source="alpaca_iex")
           for d in (DAYS[2], TODAY) for s in sessions.expected_rth_slots(d)]
    a, b = Env(tmp_path / "a"), Env(tmp_path / "b")
    try:
        H.write_csv(a.root / "es.csv", es)
        a.ingest()
        H.write_csv(b.root / "es.csv", es)
        H.write_csv(b.root / "qqq.csv", qqq)
        b.ingest()
        assert _snapshot(a.con, "ES") == _snapshot(b.con, "ES") and _snapshot(a.con, "ES")["der"]
        td = b.con.execute("SELECT contract_id, roll_rule_version, complete FROM trading_days WHERE instrument_root='QQQ'").fetchall()
        assert [tuple(t) for t in td] == [("QQQ", "none", 1)] * 2
        assert _snapshot(b.con, "QQQ")["der"] == [] and _snapshot(b.con, "QQQ")["rl"] == []
        # 全部重算（--rebuild）也照样分开
        from trading_agent.pipeline import run_ingest
        run_ingest(b.settings, b.con, rebuild=True, write_report=False)
        assert _snapshot(a.con, "ES")["td"] == _snapshot(b.con, "ES")["td"]
    finally:
        a.con.close()
        b.con.close()


def test_report_with_equity_rows(tmp_path):
    e = Env(tmp_path)
    try:
        H.write_csv(e.root / "qqq.csv", [H.bar(s, 600, root="QQQ", contract="QQQ", source="alpaca_iex")
                                         for s in sessions.expected_rth_slots(TODAY)])
        r = e.ingest()                                                     # 带可得性报告
        assert r["ok"] and e.report.is_file()
    finally:
        e.con.close()


# ---------------------------------------------------------------- 知识库输入
def _qqq_down(e):
    o = sessions.rth_bounds(TODAY)[0]
    rows = [H.bar(s, 600 + (i % 2) * 10, close=600 + (i % 2) * 10, high=601 + (i % 2) * 10, low=599 + (i % 2) * 10,
                  root="QQQ", contract="QQQ", source="alpaca_iex")
            for d in DAYS for i, s in enumerate(sessions.expected_rth_slots(d))]   # 每天区间约 12 美元
    rows += [H.bar(o + 300 * i, 600 - i, close=600 - i, high=600.5 - i, low=599.5 - i, root="QQQ", contract="QQQ",
                   source="alpaca_iex") for i in range(12)]
    H.write_csv(e.root / "qqq.csv", rows)
    e.ingest()


def test_qqq_plan_gets_bar_inputs_and_reminder(env):
    _qqq_down(env)
    now = H.et(TODAY, 10, 30, 10)
    inp = plans.parse_quick("QQQ L 589 587 593 10 抄底".split(), env.settings, TODAY)
    r = plans.create(env.settings, env.con, account_id=M.ACCT, scope=env.scope, strategy=M.T.PA, inp=inp,
                     risk_cfg=M.FUNDED, manual_cfg=M.MAN, now_utc=now, snapshot_fetched_at=now - 5)
    k = r["knowledge"]
    x = k["inputs"]
    assert x["bars_below_ema_last10"] == 10 and x["bars_above_ema_last10"] == 0
    assert x["position_in_day_range"] is not None and x["in_tight_trading_range"] is False
    assert x["new_second_entry_setup"] is None and k["evidence"]["contract_id"] == "QQQ"
    st = {s["id"]: s["status"] for s in k["rules"]}
    assert st["R-CTX-014"] == "FIRED" and st["R-RISK-005"] == "INSUFFICIENT_INPUT"
    assert [m["rule_id"] for m in k["reminders"]] == ["R-CTX-014"]
    assert "R-CTX-014" in r["check"]["knowledge_refs"]["ids"] and r["check"]["strategy_alignment"] == "UNKNOWN"


def test_qqq_premarket_is_stale(env):
    _qqq_down(env)
    x, ev = KI.bar_inputs(env.con, env.settings, "QQQ", H.et(TODAY, 9, 0), max_age_bars=2, tight_bars=10,
                          tight_adr_fraction=0.25)
    assert all(v is None for v in x.values()) and "过期" in ev["why"]


# ---------------------------------------------------------------- 只读
def test_bars_module_has_no_network_code():
    src = (H.PROJECT / "src" / "trading_agent" / "sources" / "alpaca_bars.py").read_text(encoding="utf-8")
    col = (H.PROJECT / "src" / "trading_agent" / "equity_bars.py").read_text(encoding="utf-8")
    for text in (src, col):
        assert not re.search(r"urllib|requests|http\.client|socket|urlopen", text)
        assert not re.search(r"POST|DELETE|PATCH|place_|submit_order|cancel_order|close_position", text)


def test_transport_rejects_unknown_endpoint():
    from trading_agent.sources import alpaca_rest
    t = alpaca_rest.RestTransport("k", "s")
    with pytest.raises(AlpacaError, match="不是登记的读取端点"):
        t.get("orders_submit")

"""知识库规则输入（knowledge/inputs.py）与计划预检里的知识库提醒。合成 K 线。"""
import copy
import dataclasses
import json

import pytest
import yaml

import helpers as H
import manual_helpers as M
import test_engine_runner as T
from trading_agent import knowledge, sessions
from trading_agent.config import ConfigError
from trading_agent.knowledge import inputs as KI
from trading_agent.manual import config as MC, plans

D1 = T.D1                                          # 2025-11-25 星期二
RULES = ("R-RISK-005", "R-RISK-006", "R-CTX-014", "R-CTX-015", "R-CTX-016", "R-CTX-017")


def b(s, p, **kw):
    return H.bar(s, p, close=p, high=p + 0.5, low=p - 0.5, **kw)


def prior_days(n=3):
    """当日之前 n 个完整 RTH 交易日，每天单边 77 × 0.5 点，日区间约 39.5 点（158 tick）。"""
    out, d = [], D1
    for _ in range(n):
        d = sessions.prev_trading_day(d)
        out += [b(s, 4900 + i * 0.5) for i, s in enumerate(sessions.expected_rth_slots(d))]
    return out


def eth(price=5000.0, start=(3, 0)):
    """当日 03:00 至 RTH 开盘的平盘夜盘（78 根）。"""
    s, end, out = H.et(D1, *start), sessions.rth_bounds(D1)[0], []
    while s < end:
        out.append(b(s, price))
        s += 300
    return out


def rth(prices):
    """当日 09:30 起的 RTH K 线。"""
    o = sessions.rth_bounds(D1)[0]
    return [b(o + 300 * i, p) for i, p in enumerate(prices)]


def load(env, rows):
    T.load(env, rows)


def at(hh, mm, ss=10):
    return H.et(D1, hh, mm, ss)


def bars_in(env, now, **kw):
    kw.setdefault("max_age_bars", 2)
    kw.setdefault("tight_bars", 10)
    kw.setdefault("tight_adr_fraction", 0.25)
    return KI.bar_inputs(env.con, env.settings, "ES", now, **kw)


DOWN = [5000 - i for i in range(12)]               # 09:30–10:25 每根跌 1 点
FLAT = [5000.0] * 12


# ---------------------------------------------------------------- 2.3 K 线类输入
def test_downtrend_counts_and_day_position(env):
    load(env, prior_days() + eth() + rth(DOWN))
    x, ev = bars_in(env, at(10, 30))
    assert (x["bars_below_ema_last10"], x["bars_above_ema_last10"]) == (10, 0)
    # RTH 高 5000.5、低 4988.5，最新收盘 4989 → (4989-4988.5)/12
    assert x["position_in_day_range"] == round(0.5 / 12, 4)
    assert x["in_tight_trading_range"] is False and ev["tight_range_height_ticks"] == 40   # 最近 10 根：4998.5..4988.5
    assert ev["adr10_ticks"] == 158 and ev["source"] == "fixsrc" and ev["contract_id"] == "ESZ2025"
    assert KI.time_et_minutes(at(10, 30)) == 630


def test_unclosed_bar_and_late_revision_not_used(env):
    load(env, prior_days() + eth() + rth(DOWN))
    base, _ = bars_in(env, at(10, 30))
    assert bars_in(env, at(10, 32, 30))[0] == base                   # 10:30 那根还没收线
    # 最后一根（10:25）在 10:40 才出现 revision 2，收盘上移 10 点
    last = env.con.execute("SELECT * FROM bars WHERE timeframe='5m' ORDER BY bar_start_utc DESC, revision DESC LIMIT 1").fetchone()
    cols = last.keys()
    row = dict(zip(cols, last))
    row.update(revision=2, close=row["high"] + 40, high=row["high"] + 40, available_at_utc=at(10, 40, 0))   # +10 点
    env.con.execute(f"INSERT INTO bars ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", [row[c] for c in cols])
    env.con.commit()
    assert bars_in(env, at(10, 30))[0] == base                       # 当时看不见 revision 2
    later, _ = bars_in(env, at(10, 40, 30), max_age_bars=10)
    assert later["position_in_day_range"] == round(11 / 12, 4)       # 看得见之后用它：收盘 4999.5


def test_stale_market_data_makes_bar_inputs_missing(env):
    load(env, prior_days() + eth() + rth(DOWN))
    x, ev = bars_in(env, at(11, 10), max_age_bars=3)                 # 最近一根 10:30 收线，40 分钟前
    assert all(x[k] is None for k in KI.BAR_INPUTS) and "过期" in ev["why"]
    full, _ = KI.compute(env.con, env.settings, account_id="a", root="ES", side="LONG", now_utc=at(11, 10), equity=False,
                         strategy_available=False, alignment=None, label=None, max_age_bars=3, tight_bars=10,
                         tight_adr_fraction=0.25)
    assert full["time_et_minutes"] == 670                            # 时刻只依赖时钟


def test_ema_not_ready(env):
    load(env, [b(at(8, 15, 0) + 300 * i, 5000) for i in range(15)])     # 08:15–09:30 共 15 根
    x, ev = bars_in(env, at(9, 30))
    assert x["bars_below_ema_last10"] is None and x["bars_above_ema_last10"] is None and "未就绪" in ev["ema"]


def test_close_equal_to_ema_counts_on_neither_side(env):
    load(env, eth())                                                 # 78 根完全平盘：EMA 恰好等于收盘
    x, _ = bars_in(env, at(9, 30))
    assert (x["bars_below_ema_last10"], x["bars_above_ema_last10"]) == (0, 0)


def test_premarket(env):
    load(env, prior_days() + eth())
    x, _ = bars_in(env, at(9, 0, 0))
    assert x["position_in_day_range"] is None and x["in_tight_trading_range"] is None
    assert x["bars_below_ema_last10"] is not None and KI.time_et_minutes(at(9, 0, 0)) == 540


def test_tight_range_true_false_and_insufficient(env):
    load(env, prior_days() + eth() + rth(FLAT))
    x, ev = bars_in(env, at(10, 30))
    assert x["in_tight_trading_range"] is True and ev["tight_range_height_ticks"] == 4          # 1 点 ≤ 0.25 × 39.5 点
    assert bars_in(env, at(10, 30), tight_adr_fraction=0.02)[0]["in_tight_trading_range"] is False
    assert bars_in(env, at(10, 0))[0]["in_tight_trading_range"] is None                       # 只有 6 根 RTH


def test_tight_range_missing_without_adr(env):
    load(env, eth() + rth(FLAT))
    x, ev = bars_in(env, at(10, 30))
    assert x["in_tight_trading_range"] is None and ev["adr"] == "ADR10 不可用"


def test_no_day_row_means_missing(env):
    x, ev = bars_in(env, at(10, 30))
    assert all(v is None for v in x.values()) and ev["why"] == "当日没有行情来源"


# ---------------------------------------------------------------- 2.3 账本类输入
def _close(env, tid, *, side="LONG", contract="ESZ2025", kind="STOP", when=None, quarantined=0, account="acct1"):
    env.con.execute(
        "INSERT INTO manual_trades (trade_id, account_id, contract_id, side, quantity, price_ticks, executed_at_utc,"
        " source, imported_at_utc, fill_key, effect, trading_day, exit_kind, quarantined)"
        " VALUES (?,?,?,?,1,20000,?,'t',0,?,'CLOSE',?,?,?)",
        (tid, account, contract, side, when or at(10, 0), tid, D1.isoformat(), kind, quarantined))
    env.con.commit()


def test_stops_same_direction_today(env):
    _close(env, "t1")
    _close(env, "t2", side="SHORT")                     # 方向不同
    _close(env, "t3", contract="NQZ2025")               # 品种不同
    _close(env, "t4", quarantined=1)                    # 已隔离
    _close(env, "t5", kind="TARGET")                    # 不是止损
    _close(env, "t6", when=at(11, 0))                   # 预检之后
    _close(env, "t7", account="other")                  # 别的账户
    assert KI.stops_same_direction_today(env.con, env.settings, "acct1", "ES", "LONG", at(10, 30)) == 1
    assert KI.stops_same_direction_today(env.con, env.settings, "acct1", "ES", "SHORT", at(10, 30)) == 1
    assert KI.stops_same_direction_today(env.con, env.settings, "acct1", "ES", "LONG", at(11, 30)) == 2


def test_new_second_entry_setup_rules():
    assert KI.new_second_entry_setup("LONG", "ALIGNED", "H2", True) is True
    assert KI.new_second_entry_setup("SHORT", "ALIGNED", "L2", True) is True
    assert KI.new_second_entry_setup("LONG", "ALIGNED", "H1", True) is False
    assert KI.new_second_entry_setup("LONG", "ALIGNED", "L2", True) is False
    assert KI.new_second_entry_setup("LONG", "UNKNOWN", None, True) is False
    assert KI.new_second_entry_setup("LONG", "ALIGNED", "H2", False) is None


def test_equity_inputs_all_missing_and_no_prev_month_r(env):
    x, ev = KI.compute(env.con, env.settings, account_id="acct1", root="QQQ", side="LONG", now_utc=at(10, 30),
                       equity=True, strategy_available=False, alignment=None, label=None, max_age_bars=2,
                       tight_bars=10, tight_adr_fraction=0.25)
    assert all(x[k] is None for k in (*KI.BAR_INPUTS, "new_second_entry_setup", "prev_month_net_r"))
    assert set(x) == set(KI.ALL_INPUTS)


# ---------------------------------------------------------------- 1.1 配置
def test_knowledge_config_parse_and_shipped_rules_exist():
    c = MC.load_manual(H.TEST_PROJECT).knowledge
    assert c.enabled is True and c.rules == RULES and (c.tight_range_bars, c.tight_range_adr_fraction) == (10, 0.25)
    kb = knowledge.load_default(H.PROJECT)
    assert all(r in kb.rules for r in c.rules)
    raw = yaml.safe_load((H.TEST_PROJECT / "config" / "manual.yaml").read_text(encoding="utf-8"))
    r = copy.deepcopy(raw)
    del r["knowledge"]
    assert MC.parse_manual(r).knowledge.enabled is False                       # 缺省关闭
    for bad in ({"enabled": "yes"}, {"enabled": True, "rules": []}, {"rules": ["X-1"]},
                {"rules": ["R-CTX-014", "R-CTX-014"]}, {"tight_range": {"bars": 1}},
                {"tight_range": {"adr_fraction": 2}}):
        r = copy.deepcopy(raw)
        r["knowledge"] = {**raw["knowledge"], **bad}
        with pytest.raises(ConfigError):
            MC.parse_manual(r)


# ---------------------------------------------------------------- 3.3 预检
def _cfg(**kw):
    return dataclasses.replace(M.MAN, knowledge=dataclasses.replace(M.MAN.knowledge, **kw))


def _create(env, text, now, man=None):
    return plans.create(env.settings, env.con, account_id=M.ACCT, scope=env.scope, strategy=T.PA,
                        inp=M.quick(env, text), risk_cfg=M.FUNDED, manual_cfg=man or M.MAN, now_utc=now,
                        snapshot_fetched_at=now - 5)


def _status(r):
    return {x["id"]: x["status"] for x in r["knowledge"]["rules"]}


def test_downtrend_long_plan_gets_reminder_without_changing_conclusion(env):
    load(env, prior_days() + eth() + rth(DOWN))
    now = at(10, 30)
    r = _create(env, "ES L 4989 4985 4997 1 抄底", now)
    k = r["knowledge"]
    assert k["status"] == "OK" and k["kb_version"] == knowledge.load_default(H.PROJECT).version
    st = _status(r)
    assert list(st) == list(RULES) and st["R-CTX-014"] == "FIRED" and st["R-CTX-015"] == "NOT_FIRED"
    assert st["R-RISK-006"] == "INSUFFICIENT_INPUT" and st["R-RISK-005"] == "INSUFFICIENT_INPUT"   # 没有纸面运行
    miss = {x["id"]: x["missing"] for x in k["rules"]}
    assert miss["R-RISK-005"] == ["new_second_entry_setup"] and "prev_month_net_r" in miss["R-RISK-006"]
    (rem,) = k["reminders"]
    assert rem["rule_id"] == "R-CTX-014" and rem["inputs"] == {"bars_below_ema_last10": 10}
    assert rem["thresholds"] == {"min_bars_one_side": 7} and rem["effectiveness"] == "UNVALIDATED"
    assert "10 根收在 EMA20 下方（阈值 7）" in rem["text"] and "UNVALIDATED" in rem["text"]
    refs = r["check"]["knowledge_refs"]
    assert refs["kb_version"] == k["kb_version"] and refs["ids"][0] == "R-CTX-014" and "KU-NTC-RV-016" in refs["ids"]
    # 关掉知识库再预检一次：结论、标记、风险完全一样
    off = plans.precheck(env.settings, env.con, plan_id=r["plan_id"], account_id=M.ACCT, scope=env.scope, strategy=T.PA,
                         inp=M.quick(env, "ES L 4989 4985 4997 1 抄底"), risk_cfg=M.FUNDED, manual_cfg=_cfg(enabled=False),
                         now_utc=now, snapshot_fetched_at=now - 5)
    assert "knowledge" not in off and "knowledge_refs" not in off["check"]
    assert {k2: v for k2, v in r["check"].items() if k2 != "knowledge_refs"} == off["check"]
    assert r["risk"] == off["risk"]
    stored = json.loads(env.con.execute("SELECT pretrade_json FROM trader_plans WHERE plan_id=?",
                                        (r["plan_id"],)).fetchone()[0])
    assert stored["knowledge"]["reminders"][0]["rule_id"] == "R-CTX-014"
    # 激活：风险预留照常
    a = M.activate(env, r["plan_id"], now=now + 5)
    assert a["status"] == "ACTIVE" and a["reserved"] is True and a["knowledge"]["reminders"]


def test_fired_but_other_direction_gives_no_reminder(env):
    load(env, prior_days() + eth() + rth(DOWN))
    r = _create(env, "ES S 4989 4993 4981 1 顺势", at(10, 30))
    assert _status(r)["R-CTX-014"] == "FIRED" and r["knowledge"]["reminders"] == []
    assert "knowledge_refs" not in r["check"]


def test_tight_range_reminder_and_refs(env):
    load(env, prior_days() + eth() + rth(FLAT))
    r = _create(env, "ES L 5000 4996 5008 1 区间", at(10, 30))
    rem = {m["rule_id"]: m for m in r["knowledge"]["reminders"]}
    assert "R-CTX-016" in rem and rem["R-CTX-016"]["definition"]["height_ticks"] == 4
    assert "不超过 ADR10" in rem["R-CTX-016"]["text"]
    ids = r["check"]["knowledge_refs"]["ids"]
    assert "R-CTX-016" in ids and "KU-NTC-RG-006" in ids and len(ids) <= 20


def test_midday_middle_of_range_reminder(env):
    prices = [5000 + (i % 2) * 6 for i in range(29)] + [5003]         # 09:30–11:55 在 4999.5–5006.5 之间来回，最后收在中间
    load(env, prior_days() + eth() + rth(prices))
    r = _create(env, "ES S 5002 5006 4994 1 午间", at(12, 0))
    st = _status(r)
    assert st["R-CTX-017"] == "FIRED" and r["knowledge"]["inputs"]["time_et_minutes"] == 720
    assert r["knowledge"]["inputs"]["position_in_day_range"] == 0.5
    assert any("美东 12:00" in m["text"] for m in r["knowledge"]["reminders"])


def test_strategy_available_gives_boolean_second_entry(env):
    now = M.paper_state(env, 5)
    r = _create(env, "ES L 5000 4996 5008 1 test", now)
    assert isinstance(r["knowledge"]["inputs"]["new_second_entry_setup"], bool)


def test_kb_failure_does_not_break_precheck(env, monkeypatch):
    load(env, prior_days() + eth() + rth(DOWN))

    def boom(*a, **kw):
        raise knowledge.LoadError("坏了")
    monkeypatch.setattr(knowledge, "load_default", boom)
    r = _create(env, "ES L 4989 4985 4997 1 抄底", at(10, 30))
    assert r["status"] == "DRAFT" and r["knowledge"]["status"] == "UNAVAILABLE" and "坏了" in r["knowledge"]["error"]
    assert "knowledge_refs" not in r["check"] and r["check"]["conclusion"] in ("ALIGNED", "DEVIATES", "BLOCKED_BY_RISK")


def test_unknown_rule_id_is_unavailable(env):
    r = _create(env, "ES L 5000 4996 5008 1 test", at(10, 30), man=_cfg(rules=("R-CTX-999",)))
    assert r["knowledge"]["status"] == "UNAVAILABLE" and "R-CTX-999" in r["knowledge"]["error"]


def test_disabled_writes_no_knowledge(env):
    r = _create(env, "ES L 5000 4996 5008 1 test", at(10, 30), man=_cfg(enabled=False))
    assert "knowledge" not in r


def test_equity_plan_all_insufficient(env):
    r = _create(env, "QQQ L 600 598 605 10 test", at(10, 30))
    assert set(_status(r).values()) == {"INSUFFICIENT_INPUT"} and r["knowledge"]["reminders"] == []
    assert "knowledge_refs" not in r["check"]


def test_cli_knowledge_lines():
    from trading_agent.cli import _knowledge_lines
    assert _knowledge_lines({}) == ""
    assert "不可用" in _knowledge_lines({"knowledge": {"status": "UNAVAILABLE", "error": "x"}})
    text = _knowledge_lines({"knowledge": {"status": "OK", "kb_version": "0.88.0+abc", "reminders": [{"text": "R-CTX-014 …"}],
                                           "rules": [{"id": "R-RISK-006", "status": "INSUFFICIENT_INPUT"}]}})
    assert "UNVALIDATED，只提醒，不改结论" in text and "1 条" in text and "输入不足 R-RISK-006" in text
    assert text.endswith("\n- R-CTX-014 …")

"""watch 的知识库提醒（KNOWLEDGE_REMINDER）：新开仓、加仓、新入场挂单时对照知识库规则；不进纪律指标，复盘单列。"""
import dataclasses
import json

import helpers as H
import manual_helpers as M
import test_engine_runner as T
import test_knowledge_pretrade as KP
from trading_agent import knowledge
from trading_agent.manual import discipline as DC, plans
from trading_agent.review import build as RB

KR = "KNOWLEDGE_REMINDER"
ONLY_KB = dataclasses.replace(M.MAN, rules={r: False for r in M.MAN.rules})       # 只看知识库提醒


def man(base=ONLY_KB, **kw):
    return dataclasses.replace(base, knowledge=dataclasses.replace(base.knowledge, **kw))


def kb_alerts(env):
    return [dict(x) for x in env.con.execute("SELECT * FROM discipline_alerts WHERE rule=? ORDER BY created_at_utc",
                                              (KR,))]


def buy_limit(price, oid="B1", qty=1, contract="ESZ5", side="BUY", kind="LIMIT"):
    return {"order_id": oid, "contract": contract, "side": side, "kind": kind, "quantity": qty, "price": price}


def down(env):
    """ES 下跌：最近 10 根全部收在 EMA20 下方。返回 10:30:10。"""
    KP.load(env, KP.prior_days() + KP.eth() + KP.rth(KP.DOWN))
    return KP.at(10, 30)


def spy(monkeypatch):
    """记录 watch 调用共用求值函数的参数。"""
    calls = []
    real = plans.evaluate_knowledge

    def wrap(*a, **kw):
        calls.append(kw)
        return real(*a, **kw)
    monkeypatch.setattr(plans, "evaluate_knowledge", wrap)
    return calls


# ---------------------------------------------------------------- 新挂入场单
def test_limit_buy_in_downtrend_reminds_once_then_fill_is_quiet(env):
    now = down(env)
    M.snapshot(env, now - 5)
    assert M.poll(env, now, man=ONLY_KB)["alerts"] == []                  # 第一轮：记下挂单集合（空）
    M.snapshot(env, now + 55, orders=[buy_limit(4988)])
    r = M.poll(env, now + 60, man=ONLY_KB)
    (a,) = r["alerts"]
    assert a["rule"] == KR and a["level"] == "INFO" and a["position_key"] == f"{M.ACCT}:ESZ2025:LONG:R-CTX-014"
    assert "新挂 ESZ2025 买单 B1" in a["message"] and "10 根收在 EMA20 下方（阈值 7）" in a["message"]
    assert "UNVALIDATED" in a["message"] and "不改预检结论" not in a["message"]
    (row,) = kb_alerts(env)
    d = json.loads(row["detail_json"])
    assert d["trigger"] == "ENTRY_ORDER" and d["order_id"] == "B1" and d["kb_rule_id"] == "R-CTX-014"
    assert d["inputs"] == {"bars_below_ema_last10": 10} and d["thresholds"] == {"min_bars_one_side": 7}
    assert d["kb_version"] == knowledge.load_default(H.PROJECT).version
    assert d["knowledge_refs"]["ids"][0] == "R-CTX-014" and "KU-NTC-RV-016" in d["knowledge_refs"]["ids"]
    alert_row = env.con.execute("SELECT level, kind FROM alerts WHERE kind=?", (KR,)).fetchone()
    assert tuple(alert_row) == ("INFO", KR)                               # 进告警表，由分发推送
    # 3 分钟后成交：同一方向同一规则在静默窗口内不再提醒
    M.snapshot(env, now + 175, [M.pos(1, 4988)])
    assert M.poll(env, now + 180, man=ONLY_KB)["alerts"] == [] and len(kb_alerts(env)) == 1


def test_first_round_and_gap_orders_are_not_new(env):
    now = down(env)
    M.snapshot(env, now - 5, orders=[buy_limit(4988)])
    assert M.poll(env, now, man=ONLY_KB)["alerts"] == []                  # 启动时已有的挂单只记录
    M.snapshot(env, now + 55, orders=[buy_limit(4988)])
    assert M.poll(env, now + 60, man=ONLY_KB)["alerts"] == []             # 同一张单，不是新的
    # 断了一段（超过过期阈值 120 秒）后出现的挂单，也只记录不提醒
    M.snapshot(env, now + 295, orders=[buy_limit(4988), buy_limit(4987, oid="B2")])
    assert M.poll(env, now + 300, man=ONLY_KB)["alerts"] == [] and kb_alerts(env) == []


def test_exit_side_and_protective_orders_not_evaluated(env, monkeypatch):
    now = down(env)
    M.snapshot(env, now - 5, [M.pos(-1, 4990)])
    M.poll(env, now, man=ONLY_KB)
    calls = spy(monkeypatch)
    M.snapshot(env, now + 55, [M.pos(-1, 4990)],
               [M.stop_order(4995, side="BUY", oid="S9"), buy_limit(4980, oid="TP")])   # 空仓的保护止损和止盈买单
    M.poll(env, now + 60, man=ONLY_KB)
    assert calls == [] and kb_alerts(env) == []


def test_fired_but_other_direction_does_not_remind(env):
    now = down(env)
    M.snapshot(env, now - 5)
    M.poll(env, now, man=ONLY_KB)
    M.snapshot(env, now + 55, [M.pos(-1, 4989)], [buy_limit(4980, oid="X", side="SELL")])   # 下跌中开空、挂卖单
    assert M.poll(env, now + 60, man=ONLY_KB)["alerts"] == [] and kb_alerts(env) == []


# ---------------------------------------------------------------- 新开仓与加仓
def test_open_and_add_trigger(env):
    now = down(env)
    cfg = dataclasses.replace(ONLY_KB, quiet_window_minutes=0)
    M.snapshot(env, now - 5, [M.pos(1, 4989)])
    (a,) = M.poll(env, now, man=cfg)["alerts"]
    assert "新开 ESZ2025 多仓 1" in a["message"]
    M.snapshot(env, now + 55, [M.pos(2, 4988.5)])
    (b,) = M.poll(env, now + 60, man=cfg)["alerts"]
    assert "ESZ2025 多仓加到 2" in b["message"]
    assert [json.loads(x["detail_json"])["trigger"] for x in kb_alerts(env)] == ["OPEN", "ADD"]
    M.snapshot(env, now + 115, [M.pos(1, 4988.5)])                       # 减仓不触发
    assert M.poll(env, now + 120, man=cfg)["alerts"] == []


def test_stale_bars_no_reminder(env):
    KP.load(env, KP.prior_days() + KP.eth() + KP.rth(KP.DOWN))
    now = KP.at(11, 30)                                                   # 最近一根 10:25 收线，早已过期
    M.snapshot(env, now - 5, [M.pos(1, 4989)])
    r = M.poll(env, now, man=ONLY_KB)
    assert r["alerts"] == [] and r["unknown"] == []


# ---------------------------------------------------------------- 策略输入、股票
def test_strategy_inputs_only_for_same_root(env, monkeypatch):
    now = M.paper_state(env, 4, mirror=True)
    calls = spy(monkeypatch)
    M.snapshot(env, now, [M.pos(1, 4995), M.pos(-1, 20000, contract="NQZ5")])
    M.poll(env, now + 1, man=ONLY_KB)
    by_root = {c["root"]: c for c in calls}
    assert by_root["ES"]["strategy_available"] is True and by_root["ES"]["alignment"] in ("ALIGNED", "DEVIATES")
    assert by_root["NQ"]["strategy_available"] is False and by_root["NQ"]["alignment"] is None


def test_equity_order_without_bars_is_quiet(env, monkeypatch):
    now = KP.at(10, 30)
    M.snapshot(env, now - 5)
    M.poll(env, now, man=ONLY_KB)
    calls = spy(monkeypatch)
    M.snapshot(env, now + 55, orders=[buy_limit(598, oid="Q1", qty=50, contract="QQQ")])
    r = M.poll(env, now + 60, man=ONLY_KB)
    assert r["alerts"] == [] and r["unknown"] == []
    (c,) = calls
    assert c["root"] == "QQQ" and c["equity"] is True and c["strategy_available"] is False


# ---------------------------------------------------------------- 失败隔离与开关
def test_knowledge_failure_does_not_block_other_rules(env, monkeypatch):
    def boom(*a, **kw):
        raise RuntimeError("知识库坏了")
    monkeypatch.setattr(plans, "evaluate_knowledge", boom)
    now = down(env)
    full = dataclasses.replace(M.MAN, rules={**M.MAN.rules, "UNPLANNED_ENTRY": False})
    M.snapshot(env, now - 5, [M.pos(1, 4989)])
    r = M.poll(env, now, man=full)                                        # 新开仓：知识库求值失败
    assert r["status"] == "OK" and r["alerts"] == []
    assert {"rule": KR, "position_key": f"{M.ACCT}:ESZ2025:LONG", "why": "RuntimeError: 知识库坏了"} in r["unknown"]
    M.snapshot(env, now + 115, [M.pos(1, 4989)])
    r = M.poll(env, now + 120, man=full)                                  # 其他规则照常
    assert [a["rule"] for a in r["alerts"]] == ["NAKED_POSITION"]


def test_switches(env, monkeypatch):
    now = down(env)
    calls = spy(monkeypatch)
    for cfg in (man(watch=False), man(enabled=False)):
        env.con.execute("DELETE FROM watch_state")
        M.snapshot(env, now - 5, [M.pos(1, 4989)])
        assert M.poll(env, now, man=cfg)["alerts"] == []
    assert calls == [] and kb_alerts(env) == []


def test_config_watch_flag(env):
    from trading_agent.config import ConfigError
    from trading_agent.manual import config as MC
    import copy
    import pytest
    import yaml
    raw = yaml.safe_load((H.PROJECT / "config" / "manual.yaml").read_text(encoding="utf-8"))
    assert MC.parse_manual(raw).knowledge.watch is True
    r = copy.deepcopy(raw)
    del r["knowledge"]["watch"]
    assert MC.parse_manual(r).knowledge.watch is True                     # 缺省为开
    r["knowledge"]["watch"] = "yes"
    with pytest.raises(ConfigError):
        MC.parse_manual(r)
    assert MC.LEVELS[KR] == "INFO" and KR not in MC.RULES


# ---------------------------------------------------------------- 纪律指标与复盘
def _insert(env, rule, at, aid, detail=None, resolved=None):
    env.con.execute(
        "INSERT INTO discipline_alerts (alert_id, account_id, rule, detail_json, created_at_utc, trading_day,"
        " position_key, level, message, resolved_at_utc) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (aid, M.ACCT, rule, json.dumps(detail or {}), at, T.D1.isoformat(), "k", "INFO", f"{rule} 文字", resolved))
    env.con.commit()


def test_kpis_exclude_and_review_lists_separately(env):
    import test_review as TRV
    from trading_agent.manual import trades as TM
    from trading_agent.review import seal as S
    t0 = H.et(T.D1, 10, 0)
    _insert(env, KR, t0 - 30, "da_kb1", {"kb_rule_id": "R-CTX-014", "trigger": "ENTRY_ORDER", "contract_id": "ESZ2025",
                                          "side": "LONG", "order_id": "B1", "inputs": {"bars_below_ema_last10": 9}})
    _insert(env, KR, t0 + 30, "da_kb2", {"kb_rule_id": "R-CTX-016", "trigger": "OPEN"})
    k = DC.session_kpis(env.con, M.MAN, M.ACCT, T.D1.isoformat(), H.et(T.D1, 16, 0))
    assert k["alerts"] == {}                                               # 不计入提醒指标
    import pytest
    with pytest.raises(S.SealError) as e:                                 # 只有知识库提醒：仍是没有活动
        S.seal_manual(env.settings, env.con, M.ACCT, T.D1, M.MAN, now_utc=H.et(T.D1, 17, 45))
    assert e.value.code == "NO_ACTIVITY"
    _insert(env, "NAKED_POSITION", t0 + 60, "da_n1")
    rows = [M.trade(t0, "BUY", "5010.25", fill="f1", order="o1"), M.trade(t0 + 600, "SELL", "5012.25", fill="f2", order="o2")]
    H.write_csv(env.tmp / "t.csv", rows, columns=M.TRADE_COLS)
    TM.import_trades(env.settings, env.con, env.tmp / "t.csv", risk_cfg=M.FUNDED, manual_cfg=M.MAN)
    r = RB.run(env.settings, env.con, None, None, T.D1.isoformat(), account_id=M.ACCT, seal_first=True,
               out_dir=env.tmp / "sessions", manual_cfg=M.MAN, **TRV.KW)
    d = TRV.detail(r)
    mt = d["detail"]["manual_track"]
    assert [a["rule"] for a in mt["alerts"]] == ["NAKED_POSITION"]
    assert [(x["alert_id"], x["kb_rule_id"], x["trigger"]) for x in mt["knowledge_reminders"]] == [
        ("da_kb1", "R-CTX-014", "ENTRY_ORDER"), ("da_kb2", "R-CTX-016", "OPEN")]
    obs = [o for o in d["review"]["observations"] if o["mechanism"].startswith("WATCH_ALERT")]
    assert obs and all(set(o["evidence_event_ids"]) == {"da_n1"} for o in obs)
    md = open(r["reports"]["markdown"], encoding="utf-8").read()
    assert "知识库提醒（watch" in md and "新挂入场单 `R-CTX-014`" in md and "[da_kb2]" in md

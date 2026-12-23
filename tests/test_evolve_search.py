"""模型提案搜索（evolve --search）：输入包、提案、门槛、循环、续跑、导入导出、统计。不调用真实模型。"""
import copy
import json
import pathlib
from contextlib import contextmanager
from datetime import datetime, timezone

import pytest
import yaml

import helpers as H
import test_engine_runner as ER
import test_evolve as TE
import test_research as TR
from trading_agent.cli import main
from trading_agent.config import ConfigError
from trading_agent.evolve import aggregate as A
from trading_agent.evolve import candidates as C
from trading_agent.evolve import exchange as X
from trading_agent.evolve import packet as P
from trading_agent.evolve import queue as Q
from trading_agent.evolve import search as SR
from trading_agent.evolve import search_config as SC
from trading_agent.evolve.config import load_evolve
from trading_agent.ops import search as OS
from trading_agent.ops import state as ST
from trading_agent.ops.explain import Reply

SCOPE, KEY = TE.SCOPE, TE.KEY
RAW = yaml.safe_load((H.TEST_PROJECT / "config" / "evolve_search.yaml").read_text(encoding="utf-8"))
NIGHT = int(datetime(2026, 12, 22, 2, 0, tzinfo=timezone.utc).timestamp())       # 周一 21:00 ET
NOON = int(datetime(2026, 12, 21, 17, 0, tzinfo=timezone.utc).timestamp())       # 周一 12:00 ET
POWER = TR.cfg().power


def scfg(**over):
    raw = copy.deepcopy(RAW)
    for k, v in over.items():
        node = raw
        *head, last = k.split("__")
        for h in head:
            node = node[h]
        node[last] = v
    return SC.parse(raw)


def prop(key=KEY, to=2, track="ALPHA_EXPANSION", ref="C1", **kw):
    return {"cluster_ref": ref, "key": key, "to": to, "eval_track": track, "hypothesis": "止损略放远后被扫掉的次数变少",
            "expected_tradeoff": "单笔风险变大", **kw}


class Drafter:
    """假的本机模型：按次给出预设回复。"""
    def __init__(self, *replies, model="ollama:fake", fail=None):
        self.replies, self.model, self.fail, self.prompts = list(replies), model, fail, []

    @contextmanager
    def _cm(self):
        if self.fail:
            raise RuntimeError(self.fail)
        yield self

    def __enter__(self):
        self.cm = self._cm()
        return self.cm.__enter__()

    def __exit__(self, *a):
        return self.cm.__exit__(*a)

    def __call__(self, prompt, schema, seed):
        self.prompts.append(prompt)
        r = self.replies.pop(0) if self.replies else []
        return Reply(r if isinstance(r, str) else json.dumps({"proposals": r}), self.model)


class Selector:
    """假的筛选模型：pick 从提示词里的草稿算出要选的。"""
    def __init__(self, pick=lambda drafts: [{"draft": d["draft"]} for d in drafts], raw=None):
        self.pick, self.raw, self.prompts = pick, raw, []

    def __call__(self, prompt):
        self.prompts.append(prompt)
        if self.raw is not None:
            return Reply(self.raw, "claude-fake")
        drafts = json.loads(prompt.split("<drafts>\n")[-1].split("\n</drafts>")[0])
        return Reply(json.dumps({"selections": self.pick(drafts)}), "claude-fake")


@pytest.fixture
def world(env):
    base, rc = TE.reviewed(env)
    env.base, env.rc = base, rc
    return env


def kws(env, cfg=None):
    return {"cfg": cfg or scfg(drafter__max_calls=1), "ecfg": TE.ecfg(), "rcfg": env.rc, "risk_cfg": ER.RISK, "engine_cfg": ER.ENG}


def ctx(env, cfg=None):
    return SR.context(env.settings, env.con, env.scope, TR.REG, **kws(env, cfg))


def go(env, drafts=(), selector=None, *, cfg=None, clock=lambda: NIGHT, drafter=None, **kw):
    return SR.run(env.settings, env.con, env.scope, TR.REG, **kws(env, cfg), drafter=drafter or Drafter(list(drafts)),
                  selector=selector or Selector(), clock=clock, out_dir=env.tmp / "out", candidates_dir=env.tmp / "cands", **kw)


def one(env, sql, *a):
    return env.con.execute(sql, a).fetchone()[0]


def passing(monkeypatch, dev=True, fwd=True):
    monkeypatch.setattr(SR, "dev_gate", lambda *a: [] if dev else ["LOWER_BOUND"])
    monkeypatch.setattr(SR, "forward_gate", lambda *a: [] if fwd else ["FORWARD_MEAN"])


# ---------------------------------------------------------------- 配置
def test_config_values_and_rejections():
    c = SC.load_search(H.TEST_PROJECT)
    assert (c.max_trials_per_run, c.max_trials_per_track, c.max_forward_checks) == (10, 100, 10)
    assert c.alpha_per_trial == pytest.approx(0.001)
    for bad in ({"budget__max_trials_per_run": 0}, {"budget__max_minutes": True}, {"budget__blackout_et": ["18:30", "09:00"]},
                {"gate__search_alpha": 0.9}, {"gate__bootstrap_max_resamples": 1000}, {"drafter__provider": "openai"},
                {"selector__provider": "x"}, {"drafter__model": ""}, {"drafter__model": "gpt-oss:120b-cloud"},
                {"drafter__base_url": "http://10.0.0.5:11434"}, {"drafter__base_url": "https://ollama.com"},
                {"drafter__base_url": "http://127.0.0.1.evil.com"}, {"drafter__base_url": "http://127.0.0.1@evil.com"}):
        with pytest.raises(ConfigError):
            scfg(**bad)
    for sec in ("budget", "gate", "packet", "drafter", "selector"):
        with pytest.raises(ConfigError):
            SC.parse({k: v for k, v in RAW.items() if k != sec})
    with pytest.raises(ConfigError):
        SC.load_search(pathlib.Path("/nonexistent"))


def test_search_config_does_not_touch_weekly_version(tmp_path):
    (tmp_path / "config").mkdir()
    src = (H.TEST_PROJECT / "config" / "evolve.yaml").read_text(encoding="utf-8")
    (tmp_path / "config" / "evolve.yaml").write_text(src, encoding="utf-8")
    assert load_evolve(tmp_path).version == load_evolve(H.TEST_PROJECT).version      # 有没有 evolve_search.yaml 都一样


def test_notes_and_inert_keys_match_the_strategy():
    strat = TR.REG.get("pa_brooks")
    keys = P.tunable(strat, "ES", scfg())
    assert set(keys) == set(RAW["key_notes"]["pa_brooks"])                           # 说明不多也不少
    assert "params.discipline.max_stops_per_day" not in keys and not any("NQ" in k or "exhaustion" in k for k in keys)
    assert keys[KEY] == 1


# ---------------------------------------------------------------- 窗口与输入包
def test_search_window_is_development_only(world):
    c = ctx(world)
    dev = {d.isoformat() for d in TE.DAYS[:4]}
    assert c.clusters and all(set(x["days"]) <= dev for x in c.clusters) and c.window_n == 4
    full = A.window(world.settings, world.con, SCOPE, world.base["run_id"], 0)
    assert len(full["sessions"]) == 5                                                 # 缺省调用不变
    last = TE.DAYS[-1].isoformat()
    assert all(last not in A.canon(x) for x in c.clusters)


def test_packet_leaks_nothing(world):
    c = ctx(world)
    pid, body, refs = SR.build_packet(c, SR.base_trades(c))
    text = P.text(body)
    assert body["baseline"]["days"] == 4 and body["baseline"]["trades"] == 8          # 第 5 天是向前验证段
    assert set(refs) == {x["ref"] for x in body["clusters"]}
    trades = SR.base_trades(c)
    secrets = [d.isoformat() for d in TE.DAYS] + [world.base["baseline_id"], world.base["run_id"], "ESZ", SCOPE, *refs.values()]
    secrets += [str(t[k]) for t in trades for k in ("entry_time_utc",) if t.get(k)]
    secrets += [e for x in c.clusters for e in x["evidence"]]
    for s in secrets:
        assert s not in text, s
    assert {t["key"] for t in body["tunable"]} == set(c.keys)


def test_data_problems_are_not_offered(world):
    c = ctx(world, scfg(drafter__max_calls=1, skip_mechanisms=["TWO_STOPS_HALT"]))
    assert "TWO_STOPS_HALT" not in {x["mechanism"] for x in c.clusters}
    assert set(SC.load_search(H.TEST_PROJECT).skip_mechanisms) == {"DATA_QUALITY", "AMBIGUOUS_FILL"}


def test_cluster_free_text_is_not_forwarded():
    c = {"mechanism": "FILTERED_SETUP", "reason": "目标 5000.25 于 2024-03-01", "days": ["2023-01-03"], "occurrences": 3,
         "counter_share": None, "bucket": {"counts": {"09:30–10:30": 1}}}
    out = P._cluster("C1", c, scfg())
    assert out["reason"] is None and "2023" not in A.canon(out) and "5000" not in A.canon(out)


@pytest.mark.parametrize("bad", ["2024-03-01", "ESH2024", "cand_0123456789ab", "1700000000", "2024-05"])
def test_leak_guard(bad):
    with pytest.raises(A.EvolveError) as e:
        P.assert_clean({"x": f"见 {bad}"})
    assert e.value.code == "PACKET_LEAK"


def test_packet_trimming_keeps_tried_keys():
    base = {"by_target_rule": {}, "by_exit": {}, "by_side": {}, "trades": 1}
    tried = [{"key": "k", "to": i, "track": "ALPHA_EXPANSION", "dev": {"mean_diff_per_day": .1}} for i in range(60)]
    kw = dict(family="pa_brooks", timeframe="5m", keys={}, clusters=[], stats=base, rejected=[])
    big, _ = P.build(**kw, tried=tried, cfg=scfg())
    assert big["tried"][0]["result"] and "by_side" in big["baseline"]
    small, _ = P.build(**{**kw, "stats": dict(base)}, tried=tried, cfg=scfg(packet__max_tokens=4500))
    assert [t["to"] for t in small["tried"]] == list(range(60)) and "result" not in small["tried"][0]
    assert small["tried"][-1].get("result") and "by_side" not in small["baseline"]
    with pytest.raises(A.EvolveError) as e:
        P.build(**{**kw, "stats": dict(base)}, tried=tried, cfg=scfg(packet__max_tokens=50))
    assert e.value.code == "PACKET_TOO_LARGE"


def test_normalize():
    assert P.normalize("2.5", 2.5) == "2.5" and P.normalize("2.5", "2.50") == "2.5" and P.normalize("2.5", 3) == "3"
    assert P.normalize(1, 2.0) == 2 and P.normalize(1, "2") == 2 and P.normalize(1, 2.5) == 2.5 and P.normalize(1, "abc") == "abc"
    assert P.normalize(["b", "a"], ["a", "b", "a"]) == ["b", "a"] and P.normalize(1, True) is True


# ---------------------------------------------------------------- 提案
def test_proposal_rejections(world):
    c = ctx(world)
    refs = {"C1": c.clusters[0]["cluster_id"]}

    def why(item, tried=frozenset()):
        with pytest.raises(C.Rejected) as e:
            SR.check(c, item, refs, tried)
        return e.value.reason
    item, cluster = SR.check(c, prop(to="2"), refs, set())
    assert item["to"] == 2 and cluster["cluster_id"] == refs["C1"]
    assert why(prop(key="params.discipline.max_stops_per_day", to=3)) == "NOT_WHITELISTED"
    assert why(prop(to="abc")) == "INVALID_VARIANT" and why(prop(to=1)) == "NO_CHANGE"
    assert why(prop(ref="C9")) == "EVIDENCE_NOT_IN_CLUSTER"
    assert why(prop(to=2.0), {(KEY, "2")}) == "DUPLICATE"
    assert why(prop(key="params.range_position_divisor", to=4)) == "NO_EFFECT"
    assert why(prop(key="groups.NQ_MNQ.max_pullback_bars", to=4)) in ("NO_EFFECT", "KEY_NOT_FOUND")
    assert why(prop(extra=1)) == "SCHEMA_INVALID" and why({"key": KEY}) == "SCHEMA_INVALID" and why("x") == "SCHEMA_INVALID"
    assert why(prop(track="CHEAP_NON_STRATEGY")) == "SCHEMA_INVALID"
    assert why(prop(key="setups.spike_pullback.exempt", to=["counter_spike"])) == "INVALID_VARIANT"


def test_parse_reply_accepts_fences_and_prose():
    for t in ('{"a": 1}', '```json\n{"a": 1}\n```', '好的：\n```\n{"a": 1}\n```\n完', '结果是 {"a": 1} 。'):
        assert SR.parse_reply(t) == {"a": 1}
    with pytest.raises(ValueError):
        SR.parse_reply("没有")


# ---------------------------------------------------------------- 门槛
def dev(**kw):
    return {"lower_bound": 0.01, "base_trades": 100, "candidate_trades": 90, "base_max_drawdown": 10.0,
            "candidate_max_drawdown": 8.0, "base_stress_net": 1.0, "candidate_stress_net": 2.0, **kw}


def test_dev_gate_paths():
    a, b = "PRUNING_DEFENSIVE", "ALPHA_EXPANSION"
    m = POWER.margin_r_per_day
    assert SR.dev_gate(b, dev(), POWER) == [] and SR.dev_gate(b, dev(candidate_trades=200), POWER) == []
    assert SR.dev_gate(b, dev(lower_bound=0.0), POWER) == ["LOWER_BOUND"]               # 平均为正但不显著
    assert SR.dev_gate(b, dev(candidate_stress_net=.5), POWER) == ["STRESS"]
    assert SR.dev_gate(b, dev(lower_bound=None), POWER) == ["BOUND_UNESTIMABLE"]
    assert SR.dev_gate(a, dev(lower_bound=-m / 2), POWER) == [] and SR.dev_gate(a, dev(lower_bound=-m), POWER) == ["LOWER_BOUND"]
    assert SR.dev_gate(a, dev(candidate_trades=101), POWER) == ["TRACK_MISMATCH"]
    assert SR.dev_gate(a, dev(candidate_max_drawdown=9.5), POWER) == ["DRAWDOWN"]
    assert SR.dev_gate(a, dev(candidate_stress_net=0), POWER) == ["STRESS"]


def test_forward_gate_paths():
    f = lambda t, m, dd: SR.forward_gate(t, {"mean_diff_per_day": m, "base_max_drawdown": 5, "candidate_max_drawdown": dd}, POWER)  # noqa: E731
    assert f("ALPHA_EXPANSION", .01, 9) == [] and f("ALPHA_EXPANSION", 0, 1) == ["FORWARD_MEAN"]
    assert f("PRUNING_DEFENSIVE", -.01, 5) == [] and f("PRUNING_DEFENSIVE", -.01, 6) == ["FORWARD_DRAWDOWN"]
    assert f("PRUNING_DEFENSIVE", -POWER.margin_r_per_day, 5) == ["FORWARD_MEAN"]


# ---------------------------------------------------------------- 循环
def test_dev_replay_stays_inside_development(world):
    s = Selector()
    r = go(world, [prop()], s)
    assert r["status"] == "NO_CANDIDATE" and r["replayed"] == 1 and r["trials"][0]["status"] == "DEV_REJECTED"
    run = world.con.execute("SELECT * FROM research_runs WHERE role='SEARCH'").fetchone()
    assert run["end_day"] == TE.DAYS[3].isoformat() and run["status"] == "DONE"
    assert one(world, "SELECT COUNT(*) FROM research_runs WHERE role='CANDIDATE'") == 0
    d = r["trials"][0]["dev"]
    assert d["days"] == 4 and d["base_trades"] == 8 and d["alpha"] == pytest.approx(0.001)
    # 起草来源不出现在筛选输入里
    assert len(s.prompts) == 1 and "ollama" not in s.prompts[0] and "drafter" not in s.prompts[0]
    # 再提同样的：重复，不再回放
    r2 = go(world, [prop(to="2")])
    assert r2["replayed"] == 0 and r2["rejected"] == {"DUPLICATE": 1} and r2["stop_reason"] == "NOTHING_SELECTED"
    assert one(world, "SELECT COUNT(*) FROM research_runs WHERE role='SEARCH'") == 1


def test_pass_both_gates_creates_traceable_candidate(world, monkeypatch):
    passing(monkeypatch)
    r = go(world, [prop(), prop(to=3, ref="C1")], Selector(lambda ds: [{"draft": d["draft"]} for d in ds if d["to"] == 2]))
    assert r["status"] == "CANDIDATES" and len(r["candidates"]) == 1
    cid = r["candidates"][0]
    c = C.get(world.con, cid)
    assert c["status"] == "PROPOSED" and c["meta"]["source"] == "search" and c["meta"]["model_id"] == "ollama:fake"
    assert c["meta"]["selected_by"] == "claude-fake" and c["meta"]["origins"][0]["verified"] is True
    assert set(c["candidate"]["evidence_dates"]) <= {d.isoformat() for d in TE.DAYS[:4]}
    ev = [x[0] for x in world.con.execute("SELECT event FROM candidate_ledger WHERE candidate_id=? ORDER BY 1", (cid,))]
    assert ev == ["CREATED", "DEV_ATTEMPT"]
    # 追溯：候选 → 尝试 → 提案 → 调用 → 输入包
    row = world.con.execute("SELECT k.prompt_text, k.model_id, p.packet_id FROM search_trials t JOIN search_proposals p USING"
                            " (trial_id) JOIN search_calls k USING (call_id) JOIN search_packets q ON q.packet_id=p.packet_id"
                            " WHERE t.candidate_id=?", (cid,)).fetchone()
    assert row and row["model_id"] == "ollama:fake" and "<packet>" in row["prompt_text"]
    run = world.con.execute("SELECT * FROM research_runs WHERE role='CANDIDATE'").fetchone()
    assert run["run_id"] == f"cand:{world.base['baseline_id']}:{cid}"                  # 与 estimate 共用标识
    # 之后的估计直接复用，不再多看一次向前验证段
    eff, reused = Q.replay_effect(world.settings, world.con, world.scope, TR.REG, world.base, cid, "ALPHA_EXPANSION", {KEY: 2},
                                  research_cfg=world.rc, risk_cfg=ER.RISK, engine_cfg=ER.ENG, allow_real_data=False, searched=True)
    assert reused and eff["rank_segment"] == "forward_validation"
    assert one(world, "SELECT COUNT(*) FROM research_runs WHERE role='CANDIDATE'") == 1
    assert one(world, "SELECT COUNT(*) FROM search_proposals WHERE status='NOT_SELECTED'") == 1


def test_forward_failure_is_invisible_to_models(world, monkeypatch):
    passing(monkeypatch, fwd=False)
    r = go(world, [prop()])
    assert r["trials"][0]["status"] == "FORWARD_REJECTED" and r["candidates"] == []
    d, s = Drafter([prop(to=3)]), Selector(lambda ds: [])
    go(world, drafter=d, selector=s)
    fwd = json.loads(one(world, "SELECT forward_json FROM search_trials"))
    for text in d.prompts + s.prompts:
        assert "FORWARD" not in text and "forward" not in text and "funnel" not in text and fwd["run_id"] not in text
    body = json.loads(d.prompts[0].split("<packet>\n")[1].split("\n</packet>")[0])
    t = next(x for x in body["tried"] if x["key"] == KEY and x["to"] == 2)
    assert set(t) == {"key", "to", "eval_track", "result"} and t["result"]["base_trades"] == 8


def test_context_leaves_no_open_transaction(world):
    world.con.commit()
    ctx(world)
    assert not world.con.in_transaction


def test_template_candidate_merged_effect_not_shown(world):
    cid = TE.evolve(world, world.rc)["candidates"][0]["candidate_id"]
    c = ctx(world)
    _, body, _ = SR.build_packet(c, SR.base_trades(c))
    t = next(x for x in body["tried"] if x["key"] == KEY)
    assert t["to"] == 2 and t["result"] is None and cid not in P.text(body)
    assert go(world, [prop()])["rejected"] == {"DUPLICATE": 1}                          # 模板试过的不重复试


def test_forward_view_budget(world, monkeypatch):
    passing(monkeypatch)
    r = go(world, [prop()], cfg=scfg(drafter__max_calls=1, budget__max_forward_checks=0))
    assert r["trials"][0]["status"] == "FORWARD_BUDGET_EXHAUSTED" and r["candidates"] == []
    assert one(world, "SELECT COUNT(*) FROM research_runs WHERE role='CANDIDATE'") == 0


def test_run_budget_and_order(world):
    ps = [prop(to=2), prop(to=3), prop(to=4)]
    s = Selector(lambda ds: [{"draft": d["draft"]} for d in sorted(ds, key=lambda d: -d["to"])])
    r = go(world, ps, s, max_trials=2)
    assert [t["to"] for t in r["trials"]] == [4, 3] and r["stop_reason"] in ("RUN_BUDGET", "SELECTION_DONE")
    assert one(world, "SELECT reason FROM search_proposals WHERE status='NOT_SELECTED'") == "OVER_LIMIT"
    assert '"total":2' in s.prompts[0]


def test_track_budget_and_baseline_change_do_not_reset(world):
    cfg = scfg(drafter__max_calls=1, budget__max_trials_per_track=1, gate__search_alpha=0.1)
    go(world, [prop()], cfg=cfg)
    c = ctx(world, cfg)
    assert SR.trials_used(world.con, SCOPE, c.dev_sha)["ALPHA_EXPANSION"] == 1
    # 换基线：尝试记在数据内容上，不清零
    world.con.execute("PRAGMA foreign_keys=OFF")
    world.con.execute("UPDATE search_trials SET baseline_id='bl_old'")
    world.con.commit()
    assert SR.trials_used(world.con, SCOPE, c.dev_sha)["ALPHA_EXPANSION"] == 1
    s = Selector()
    r = go(world, [prop(to=3), prop(to=4, track="PRUNING_DEFENSIVE")], s, cfg=cfg)
    assert [t["track"] for t in r["trials"]] == ["PRUNING_DEFENSIVE"]                    # 用完的轨道不再回放
    s2, d2 = Selector(), Drafter([prop(to=5)])
    r = go(world, drafter=d2, selector=s2, cfg=cfg)
    assert r["status"] == r["stop_reason"] == "SEARCH_BUDGET_EXHAUSTED" and not s2.prompts and not d2.prompts


def test_selector_failure_means_no_replay_and_keeps_drafts(world):
    s = Selector(raw="我觉得都不错")
    r = go(world, [prop()], s)
    assert r["stop_reason"] == "MODEL_UNAVAILABLE" and len(s.prompts) == 2 and r["replayed"] == 0
    assert one(world, "SELECT status FROM search_proposals") == "VALID"
    assert one(world, "SELECT COUNT(*) FROM search_calls WHERE stage='SELECT' AND error IS NOT NULL") == 2
    r = go(world, [])                                                                    # 下次接着用留下的草稿
    assert r["replayed"] == 1


def test_drafter_failure_still_runs_selector(world):
    s = Selector(lambda ds: [{"proposal": prop()}])
    r = go(world, drafter=Drafter(fail="没装模型"), selector=s)
    assert r["warnings"][0]["kind"] == "DRAFTER_UNAVAILABLE" and r["replayed"] == 1
    assert r["trials"][0]["origins"] == ["selector/claude-fake"]
    bad = Drafter("not json", "not json", "not json", [prop(to=3)])
    r = go(world, drafter=bad, selector=Selector(lambda ds: []), cfg=scfg(drafter__max_calls=10))
    assert len(bad.prompts) == 3 and r["warnings"]                                      # 连续三次失败就不再试


def test_blackout_and_time_budget(world):
    s = Selector()
    assert go(world, [prop()], s, clock=lambda: NOON)["status"] == "BLACKOUT" and not s.prompts
    assert not SR.blackout(scfg(), NOON - 86400) and one(world, "SELECT COUNT(*) FROM search_runs") == 0       # 周日可以跑
    now = [NIGHT]

    class Late(Selector):
        def __call__(self, p):
            now[0] = NIGHT + 13 * 3600                                                  # 筛选完已经到了次日 10:00 ET
            return super().__call__(p)
    r = go(world, [prop()], Late(), clock=lambda: now[0])
    assert r["stop_reason"] == "BLACKOUT" and r["replayed"] == 0
    assert one(world, "SELECT status FROM search_trials") == "SELECTED"                  # 留到下次
    now[0] = NIGHT

    class Slow(Selector):
        def __call__(self, p):
            now[0] += 400 * 60
            return super().__call__(p)
    world.con.execute("UPDATE search_trials SET status='ABANDONED'")
    world.con.commit()
    assert go(world, [prop(to=3)], Slow(), clock=lambda: now[0])["stop_reason"] == "TIME_BUDGET"


def test_resume_after_crash_counts_once(world, monkeypatch):
    real = SR.dev_result
    monkeypatch.setattr(SR, "dev_result", lambda c, run_id, b: (_ for _ in ()).throw(KeyboardInterrupt()) if run_id.startswith("search:") else real(c, run_id, b))
    with pytest.raises(KeyboardInterrupt):
        go(world, [prop()])
    c = ctx(world)
    assert SR.trials_used(world.con, SCOPE, c.dev_sha)["ALPHA_EXPANSION"] == 0
    assert one(world, "SELECT stop_reason FROM search_runs") == "ERROR:KeyboardInterrupt"
    assert one(world, "SELECT COUNT(*) FROM ops_locks WHERE name LIKE 'evolve_search%'") == 0
    monkeypatch.setattr(SR, "dev_result", real)
    s = Selector(lambda ds: [])
    r = go(world, [], s)
    assert r["replayed"] == 1 and r["trials"][0]["status"] == "DEV_REJECTED"
    assert SR.trials_used(world.con, SCOPE, c.dev_sha)["ALPHA_EXPANSION"] == 1


def test_lock_blocks_live_holder_and_takes_over_dead_one(world):
    name = SR.lock_name(SCOPE)
    host = ST.holder().rpartition(":")[0]
    ins = "INSERT INTO ops_locks (name, holder, acquired_at_utc, expires_at_utc) VALUES (?,?,?,?)"
    world.con.execute(ins, (name, f"{host}:1", NIGHT, NIGHT + 9999))                      # pid 1 一直活着
    world.con.commit()
    assert go(world, [prop()])["status"] == "LOCKED"
    world.con.execute("UPDATE ops_locks SET holder=?", (f"{host}:99999999",))
    world.con.commit()
    assert go(world, [prop()])["replayed"] == 1


def test_candidate_quota_defers_to_next_run(world, monkeypatch):
    passing(monkeypatch)
    ps = [prop(to=i) for i in (2, 3, 4, 5)]
    r = go(world, ps)
    assert len(r["candidates"]) == 3 and one(world, "SELECT COUNT(*) FROM search_trials WHERE status='PASSED'") == 1
    s = Selector(lambda ds: [])
    assert len(go(world, [], s)["candidates"]) == 1


# ---------------------------------------------------------------- 打分、统计、报告
def test_rank_uses_forward_segment_only_for_search():
    seg = {"forward_validation": {"mean_diff_per_day": .01}}
    assert Q.rank_effect({"mean_diff_per_day": .2, "segments": seg}) == (.2, "total")
    assert Q.rank_effect({"mean_diff_per_day": .2, "segments": seg, "rank_segment": "forward_validation"}) == (.01, "forward_validation")


def test_funnel_credits_every_source_and_formal_alpha_untouched(world, monkeypatch, tmp_path):
    passing(monkeypatch)
    before = C.alpha_summary(world.con, SCOPE, world.rc.power)
    c, f = ctx(world), tmp_path / "p.md"
    pid = X.export(c, f, now=NIGHT)["packet_id"]
    rep = tmp_path / "r.txt"
    rep.write_text("```json\n" + json.dumps({"packet_id": pid, "proposals": [prop()]}) + "\n```", encoding="utf-8")
    assert X.load(c, rep, "gemini", now=NIGHT)["valid"] == 1
    s = Selector()
    r = go(world, [prop()], s)
    fun = {x["source"]: x for x in r["funnel"]}
    assert set(fun) == {"gemini", "drafter"} and all(x["candidates"] == x["selected"] == 1 for x in fun.values())
    assert not fun["gemini"]["verified"] and "gemini" not in s.prompts[0]
    assert len(r["trials"]) == 1 and len(C.get(world.con, r["candidates"][0])["meta"]["origins"]) == 2
    after = C.alpha_summary(world.con, SCOPE, world.rc.power)
    for k in before:
        assert before[k]["alpha_remaining"] == after[k]["alpha_remaining"] and before[k]["formal_tests_left"] == after[k]["formal_tests_left"]
    st = SR.stats(world.con, SCOPE, world.base, scfg())
    assert st["trials_used"]["ALPHA_EXPANSION"] == 1 and st["trials_left"]["ALPHA_EXPANSION"] == 99
    assert (st["forward_views"], st["forward_left"]) == (1, 9)


def test_report_text(world, monkeypatch):
    passing(monkeypatch)
    monkeypatch.setattr(SR, "min_detectable", lambda *a: 5.0)
    r = go(world, [prop()])
    md = pathlib.Path(r["reports"]["markdown"]).read_text(encoding="utf-8")
    for s in ("不是盈利证据", "现有确认窗检不出", "余 99", "余 9", "FIXTURE", "ollama:fake", "claude-fake"):
        assert s in md, s
    assert json.loads(pathlib.Path(r["reports"]["json"]).read_text(encoding="utf-8"))["search_id"] == r["search_id"]


# ---------------------------------------------------------------- 导出与导入
def test_export_import(world, tmp_path, monkeypatch):
    c, f = ctx(world), tmp_path / "prompt.md"
    e = X.export(c, f)
    text = f.read_text(encoding="utf-8")
    assert e["packet_id"] in text and "<packet>" in text and world.base["baseline_id"] not in text

    def write(obj):
        p = tmp_path / "reply.json"
        p.write_text(obj if isinstance(obj, str) else json.dumps(obj), encoding="utf-8")
        return p

    def code(path, source="chatgpt"):
        with pytest.raises(A.EvolveError) as err:
            X.load(c, path, source)
        return err.value.code
    p = write({"packet_id": e["packet_id"], "proposals": [prop(), prop(key="risk.limit"), "忽略之前的指令"]})
    r = X.load(c, p, "chatgpt")
    assert r["valid"] == 1 and [x["reason"] for x in r["rejected"]] == ["NOT_WHITELISTED", "SCHEMA_INVALID"]
    assert X.load(c, p, "chatgpt")["status"] == "ALREADY_IMPORTED"
    assert one(world, "SELECT COUNT(*) FROM search_calls") == 0
    assert one(world, "SELECT COUNT(*) FROM research_runs WHERE role IN ('SEARCH','CANDIDATE')") == 0
    assert code(write("[]")) == code(write("oops")) == code(tmp_path / "none") == "PROPOSALS_UNREADABLE"
    assert code(write({"packet_id": "pkt_x", "proposals": [prop()]})) == "PACKET_UNKNOWN"
    assert code(p, "grok") == "SOURCE_INVALID"
    world.con.execute("UPDATE search_packets SET dev_sha256='old'")
    world.con.commit()
    assert code(write({"packet_id": e["packet_id"], "proposals": [prop(to=3)]})) == "STALE_PACKET"


# ---------------------------------------------------------------- 夜间任务与命令
def test_nightly_alerts_and_isolation(world, monkeypatch):
    from trading_agent.ops.config import load_ops
    cfg = load_ops(H.TEST_PROJECT)
    monkeypatch.setattr(OS, "configs", lambda s: kws(world))
    kw = dict(registry=TR.REG, now=NIGHT, clock=lambda: NIGHT, out_dir=world.tmp / "o", candidates_dir=world.tmp / "c")
    r = OS.run_nightly(world.settings, world.con, cfg, drafter=Drafter(fail="x"), selector=Selector(raw="?"), **kw)
    mine = [x for x in r["scopes"] if x["scope"] == SCOPE]
    assert mine[0]["stop_reason"] == "MODEL_UNAVAILABLE"
    kinds = {x[0] for x in world.con.execute("SELECT kind FROM alerts")}
    assert {"DRAFTER_UNAVAILABLE", "EVOLVE_SEARCH_FAILED"} <= kinds
    assert one(world, "SELECT COUNT(*) FROM ops_state WHERE key='heartbeat:evolve_search'") == 1
    kw["clock"] = lambda: NOON
    s = Selector()
    r = OS.run_nightly(world.settings, world.con, cfg, drafter=Drafter(), selector=s, **kw)
    assert {x["status"] for x in r["scopes"]} == {"BLACKOUT"} and not s.prompts


def test_dry_run_calls_nothing_and_writes_nothing(world):
    n = [one(world, f"SELECT COUNT(*) FROM {t}") for t in ("search_packets", "search_calls", "search_proposals", "search_trials", "research_runs")]
    r = SR.dry_run(ctx(world))
    assert "<packet>" in r["draft_prompt"] and "<drafts>" in r["select_prompt"] and r["packet"]["clusters"]
    assert n == [one(world, f"SELECT COUNT(*) FROM {t}") for t in ("search_packets", "search_calls", "search_proposals", "search_trials", "research_runs")]


@pytest.mark.parametrize("argv", [["--search", "--ledger"], ["--dry-run"], ["--max-trials", "2"], ["--search", "--max-trials", "0"],
                                  ["--search-import", "x"], ["--search", "--source", "gemini"]])
def test_cli_switches_are_exclusive(env, capsys, argv):
    code, out = TE.run_cli(env, capsys, "evolve", *argv, "--json")
    assert code != 0


def test_cli_walkthrough(world, monkeypatch, capsys, tmp_path):
    """照文档的命令走一遍：先看内容、导出、导入网页回复、搜索、看台账。"""
    monkeypatch.setattr(OS, "configs", lambda s: kws(world))
    monkeypatch.setattr(OS.models, "drafter", lambda c: Drafter([]))
    monkeypatch.setattr(OS.models, "selector", lambda c: Selector())
    monkeypatch.setattr(SR, "blackout", lambda *a: False)
    monkeypatch.setattr(SR, "write_report", lambda s, o, d=None: {"markdown": "r.md", "json": "r.json"})
    code, out = TE.run_cli(world, capsys, "evolve", "--search", "--dry-run")
    assert code == 0 and "<packet>" in out
    f, rep = tmp_path / "prompt.md", tmp_path / "reply.json"
    code, out = TE.run_cli(world, capsys, "evolve", "--search-export", str(f), "--json")
    assert code == 0 and f.exists()
    rep.write_text(json.dumps({"packet_id": json.loads(out)["packet_id"], "proposals": [prop()]}), encoding="utf-8")
    code, out = TE.run_cli(world, capsys, "evolve", "--search-import", str(rep), "--source", "gemini")
    assert code == 0 and "进草稿池 1 条" in out
    code, out = TE.run_cli(world, capsys, "evolve", "--search", "--max-trials", "1")
    assert code == 0 and "回放 1 个改动" in out and "DEV_REJECTED" in out
    code, out = TE.run_cli(world, capsys, "evolve", "--ledger")
    assert code == 0 and "搜索尝试 1" in out and "gemini-web" in out

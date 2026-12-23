"""模型提案的搜索：起草 → 过滤 → 筛选 → 开发段回放 → 向前验证 → 候选。

模型只提单键改动；去留由确定性回放决定。本模块不调用模型本身：起草和筛选的调用函数由调用方给（ops/models.py）。
向前验证段的结果只落库和进报告，不进任何提示词。一次搜索不会改动正式配置，产出的只是待评测的候选。
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from jsonschema import Draft202012Validator

from .. import sessions as S
from ..config import Scope, Settings
from ..evaluation.stats import block_bound, paired
from ..ops import state as ops_state
from ..research import baseline as bl
from ..research import metrics, report, splits
from ..research.config import Perturbation, PowerConfig, ResearchConfig
from ..strategies.variants import allowed
from . import aggregate as agg
from . import candidates as cands
from . import packet, queue
from .aggregate import EvolveError, canon, sha
from .config import STRATEGY_TRACKS, EvolveConfig, Template
from .search_config import SearchConfig

LOCK_TTL = 3 * 3600                    # 比最慢的一次回放长得多；每次回放前续期
FUNNEL = ("proposed", "valid", "selected", "dev_passed", "forward_passed", "candidates")


# ---------------------------------------------------------------- 上下文
@dataclass
class Ctx:
    settings: Settings
    con: sqlite3.Connection
    scope: Scope
    registry: Any
    base: dict
    days: dict
    dev_sha: str
    fwd_sha: str
    strategy: Any
    keys: dict[str, Any]
    clusters: list[dict]
    window_n: int
    cfg: SearchConfig
    ecfg: EvolveConfig
    rcfg: ResearchConfig
    risk_cfg: Any
    engine_cfg: Any
    allow_real_data: bool = False
    fixture: bool = False

    @property
    def scope_text(self) -> str:
        return str(self.scope)

    @property
    def base_id(self) -> str:
        return self.base["baseline_id"]


def _segment_sha(con: sqlite3.Connection, registry_id: str, kind: str) -> str:
    return sha([r[0] for r in con.execute("SELECT content_sha256 FROM data_segments WHERE registry_id=? AND kind=?"
                                          " ORDER BY seq, start_day", (registry_id, kind))])


def context(settings, con, scope, registry, *, cfg, ecfg, rcfg, risk_cfg, engine_cfg, allow_real_data=False) -> Ctx:
    from .run import frozen_baseline
    base = frozen_baseline(con, str(scope))
    reg = queue.frozen_registry(con, base)
    days = report.measured_days(reg, rcfg)
    dev = days["development"]
    if not dev["valid"]:
        raise EvolveError("NO_DEV_DAYS", "没有开发段的数据")
    strategy = registry.get(scope.strategy_family)
    win = agg.window(settings, con, str(scope), base["run_id"], 0, between=(dev["valid"][0], dev["valid"][-1]))
    if not win["sessions"]:
        raise EvolveError("NO_SESSIONS", "开发段里没有已封存并已复盘的 session")
    cl = [c for c in agg.clusters(con, ecfg, win, tuple(rcfg.time_buckets_et)) if c["status"] == agg.PROMOTABLE
          and c["mechanism"] not in cfg.skip_mechanisms]
    con.commit()                                   # clusters 用到临时表，会隐式开事务；不带着它进回放
    return Ctx(settings, con, scope, registry, base, days, _segment_sha(con, base["registry_id"], splits.DEVELOPMENT),
               _segment_sha(con, base["registry_id"], splits.FORWARD), strategy,
               packet.tunable(strategy, scope.instrument_root, cfg), cl, len(win["sessions"]), cfg, ecfg, rcfg, risk_cfg,
               engine_cfg, allow_real_data, win["fixture"])


# ---------------------------------------------------------------- 开发段打分
def _stress_net(trades, valid, unit, tick_value, power: PowerConfig) -> float:
    s = metrics.summarize(trades, valid, tick_value=tick_value, research_unit=unit,
                          stress_ticks_per_side=power.stress_extra_ticks_per_side)["stress"]["net_usd"]
    return float(s / unit) if unit else float(s)


def dev_result(ctx: Ctx, run_id: str, base_trades: list[dict]) -> dict:
    """候选回放与基线主运行在开发段有效日上的逐日配对。"""
    c, p = ctx.cfg, ctx.rcfg.power
    valid, unit = ctx.days["development"]["valid"], ctx.risk_cfg.research_risk_unit_usd
    tv = ctx.settings.instrument(ctx.scope.instrument_root).tick_value_usd
    ct = metrics.load_trades(ctx.settings, ctx.con, ctx.scope, run_id, ctx.risk_cfg)
    b, x = queue.arm_stats(base_trades, valid, unit), queue.arm_stats(ct, valid, unit)
    diff = paired(b["net"], x["net"])
    lb = block_bound(diff, alpha=c.alpha_per_trial, seed=p.seed, block=p.block_length_days, resamples=c.bootstrap_resamples,
                     min_tail=c.bootstrap_min_tail, max_resamples=c.bootstrap_max_resamples)
    return {"run_id": run_id, "days": len(valid), "unit": x["unit"], "mean_diff_per_day": lb["mean"],
            "lower_bound": lb["bound"], "bound_reason": lb["reason"], "alpha": c.alpha_per_trial,
            "base_trades": b["trades"], "candidate_trades": x["trades"], "base_max_drawdown": b["max_drawdown"],
            "candidate_max_drawdown": x["max_drawdown"],
            "base_stress_net": _stress_net(base_trades, valid, unit, tv, p),
            "candidate_stress_net": _stress_net(ct, valid, unit, tv, p)}


def dev_gate(track: str, d: dict, p: PowerConfig) -> list[str]:
    """没过的条件；空列表表示通过。"""
    bad = []
    if d["lower_bound"] is None:
        return ["BOUND_UNESTIMABLE"]
    if track == "ALPHA_EXPANSION":
        if d["lower_bound"] <= 0:
            bad.append("LOWER_BOUND")
    else:
        if d["candidate_trades"] > d["base_trades"]:
            bad.append("TRACK_MISMATCH")
        if d["lower_bound"] <= -p.margin_r_per_day:
            bad.append("LOWER_BOUND")
        if d["candidate_max_drawdown"] > d["base_max_drawdown"] * (1 - p.drawdown_improvement_min_pct / 100) \
                or d["base_max_drawdown"] <= 0:
            bad.append("DRAWDOWN")
    if d["candidate_stress_net"] < d["base_stress_net"]:
        bad.append("STRESS")
    return bad


def forward_gate(track: str, seg: dict, p: PowerConfig) -> list[str]:
    m = seg["mean_diff_per_day"]
    if track == "ALPHA_EXPANSION":
        return [] if m > 0 else ["FORWARD_MEAN"]
    bad = [] if m > -p.margin_r_per_day else ["FORWARD_MEAN"]
    return bad + (["FORWARD_DRAWDOWN"] if seg["candidate_max_drawdown"] > seg["base_max_drawdown"] else [])


# ---------------------------------------------------------------- 计数
def trials_used(con, scope_text: str, dev_sha: str) -> dict[str, int]:
    """每条轨道在这份开发段数据上完成过的回放数。不看基线：换基线不清零。"""
    n = dict(con.execute("SELECT track, COUNT(*) FROM search_trials WHERE scope=? AND dev_sha256=? AND dev_json IS NOT NULL"
                         " GROUP BY 1", (scope_text, dev_sha)).fetchall())
    return {t: n.get(t, 0) for t in STRATEGY_TRACKS}


def forward_views(con, scope_text: str, fwd_sha: str) -> int:
    """这份向前验证段被候选回放看过几次。含模板候选的效应估计；同一候选在不同基线上各算一次。"""
    n, cache = 0, {}
    for rid, k in con.execute("SELECT b.registry_id, COUNT(*) FROM research_runs r JOIN baselines b USING (baseline_id)"
                              " WHERE r.scope=? AND r.role='CANDIDATE' GROUP BY 1", (scope_text,)).fetchall():
        cache.setdefault(rid, _segment_sha(con, rid, splits.FORWARD))
        n += k if cache[rid] == fwd_sha else 0
    return n


def budget(ctx: Ctx) -> dict:
    used, views = trials_used(ctx.con, ctx.scope_text, ctx.dev_sha), forward_views(ctx.con, ctx.scope_text, ctx.fwd_sha)
    return {"trials_used": used, "trials_left": {t: max(0, ctx.cfg.max_trials_per_track - n) for t, n in used.items()},
            "forward_views": views, "forward_left": max(0, ctx.cfg.max_forward_checks - views)}


# ---------------------------------------------------------------- 历史
def history(ctx: Ctx, base_trades: list[dict]) -> list[dict]:
    """试过的改动，由旧到新。预登记扰动只有开发段回放，可以带结果；模板候选的结果含向前验证段，只列键和值。"""
    out = []
    dev_end = ctx.days["development"]["all"][-1]
    for r in ctx.con.execute("SELECT run_id, track, diff_json, end_day FROM research_runs WHERE baseline_id=? AND role='VARIANT'"
                             " AND status='DONE' ORDER BY created_at_utc, run_id", (ctx.base_id,)).fetchall():
        diff = json.loads(r["diff_json"])
        if len(diff) == 1 and r["end_day"] <= dev_end:
            (k, v), = diff.items()
            if k in ctx.keys:
                out.append({"key": k, "to": packet.normalize(ctx.keys[k], v), "track": r["track"],
                            "dev": dev_result(ctx, r["run_id"], base_trades)})
    seen = {(t["key"], canon(t["to"])) for t in out}
    trials = [{"key": r["key"], "to": json.loads(r["to_json"]), "track": r["track"], "dev": json.loads(r["dev_json"])}
              for r in ctx.con.execute("SELECT * FROM search_trials WHERE baseline_id=? AND dev_json IS NOT NULL"
                                       " ORDER BY created_at_utc, seq", (ctx.base_id,))]
    seen |= {(t["key"], canon(t["to"])) for t in trials}
    for r in ctx.con.execute("SELECT eval_track, body_json FROM candidates WHERE scope=? AND category='strategy_rule'"
                             " ORDER BY created_at_utc, candidate_id", (ctx.scope_text,)).fetchall():
        d = (json.loads(r["body_json"]).get("candidate") or {}).get("exact_diff") or []
        if len(d) == 1 and d[0]["key"] in ctx.keys:
            to = packet.normalize(ctx.keys[d[0]["key"]], d[0]["to"])
            if (d[0]["key"], canon(to)) not in seen:
                out.append({"key": d[0]["key"], "to": to, "track": r["eval_track"], "dev": None})
    return out + trials


def build_packet(ctx: Ctx, base_trades: list[dict]) -> tuple[str, dict, dict]:
    p = ctx.rcfg.power
    kw = {"tick_value": ctx.settings.instrument(ctx.scope.instrument_root).tick_value_usd,
          "research_unit": ctx.risk_cfg.research_risk_unit_usd, "stress_ticks_per_side": p.stress_extra_ticks_per_side}
    stats = packet.baseline_stats(base_trades, ctx.days["development"]["valid"], tuple(ctx.rcfg.time_buckets_et), kw)
    rejected = [{"key": r["key"], "to": json.loads(r["to_json"]), "reason": r["reason"]} for r in ctx.con.execute(
        "SELECT key, to_json, reason FROM search_proposals WHERE scope=? AND baseline_id=? AND status='REJECTED'"
        " AND key IS NOT NULL AND reason<>'DUPLICATE' ORDER BY proposal_id", (ctx.scope_text, ctx.base_id))
        if r["key"] in ctx.keys]
    body, refs = packet.build(family=ctx.scope.strategy_family, timeframe=ctx.scope.timeframe, keys=ctx.keys,
                              clusters=ctx.clusters, stats=stats, tried=history(ctx, base_trades), rejected=rejected, cfg=ctx.cfg)
    return packet.packet_id(body, ctx.scope_text, ctx.dev_sha, ctx.base_id), body, refs


def base_trades(ctx: Ctx) -> list[dict]:
    return metrics.load_trades(ctx.settings, ctx.con, ctx.scope, ctx.base["run_id"], ctx.risk_cfg,
                               metrics.setup_metadata(ctx.con, ctx.base["run_id"]))


# ---------------------------------------------------------------- 提示词与 schema
def _schema(settings: Settings, name: str) -> dict:
    return json.loads((Path(settings.project_root) / "schemas" / f"{name}.schema.json").read_text(encoding="utf-8"))


def _item_schema(settings: Settings) -> dict:
    return {k: v for k, v in _schema(settings, "SearchProposal").items() if k in ("type", "additionalProperties", "properties", "required")}


def draft_schema(settings: Settings, body: dict, n: int) -> dict:
    """给支持约束解码的本机模型：键和聚类代号直接限成枚举。"""
    item = json.loads(json.dumps(_item_schema(settings)))
    item["properties"]["key"] = {"enum": [t["key"] for t in body["tunable"]]}
    item["properties"]["cluster_ref"] = {"enum": [c["ref"] for c in body["clusters"]]}
    return {"type": "object", "additionalProperties": False, "required": ["proposals"],
            "properties": {"proposals": {"type": "array", "minItems": 1, "maxItems": n, "items": item}}}


def _prompt(settings: Settings, name: str) -> str:
    return (Path(settings.project_root) / "prompts" / name).read_text(encoding="utf-8")


def draft_prompt(settings: Settings, body: dict, n: int, focus: str | None = None) -> str:
    return (_prompt(settings, "evolve-search-draft.md")
            + (f"\n这一次优先考虑与 {focus} 有关的改动，也可以提别的。\n" if focus else "")
            + f"\n给出 {n} 条。只输出一个 JSON 对象：{{\"proposals\": [ … ]}}，不要别的文字。\n<packet>\n{packet.text(body)}\n</packet>")


def select_prompt(settings: Settings, body: dict, drafts: list[dict], n: int, left: dict[str, int]) -> str:
    limits = {"total": n, **left}
    return (_prompt(settings, "evolve-search-select.md")
            + f"\n<limits>{canon(limits)}</limits>\n只输出一个符合 <schema> 的 JSON 对象，不要别的文字。\n<schema>\n"
            + json.dumps(_schema(settings, "SearchSelection"), ensure_ascii=False, separators=(",", ":"))
            + f"\n</schema>\n<packet>\n{packet.text(body)}\n</packet>\n<drafts>\n"
            + json.dumps(drafts, ensure_ascii=False, separators=(",", ":")) + "\n</drafts>")


def parse_reply(text: str) -> Any:
    """取出回复里的 JSON：允许外面包着代码块或前后有说明文字。"""
    t = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m:
        t = m.group(1).strip()
    if not t.startswith(("{", "[")):
        i, j = t.find("{"), t.rfind("}")
        t = t[i:j + 1] if 0 <= i < j else t
    return json.loads(t)


# ---------------------------------------------------------------- 提案校验
def _template(ctx: Ctx, c: dict, item: dict) -> Template:
    note = ctx.cfg.mechanism_notes.get(c["mechanism"], c["mechanism"])
    return Template(id="search", mechanism=c["mechanism"], reason=c["reason"], track=item["eval_track"], key=item["key"],
                    to=item["to"], category="strategy_rule", target="strategy_config", observed_problem=note,
                    hypothesis=item["hypothesis"], expected_tradeoff=item["expected_tradeoff"],
                    invariants=("只改这一个键", "截止强平、每日止损次数和风险上限不变"), prior_failure=None)


def assemble(ctx: Ctx, cluster: dict, item: dict) -> dict:
    """由一条提案组装完整候选并过现有的候选校验。不合格抛 Rejected。"""
    cand = cands.from_template(_template(ctx, cluster, item), cluster, strategy=ctx.strategy,
                               base_release=queue.base_release_of(ctx.base_id), cfg=ctx.ecfg, research_cfg=ctx.rcfg,
                               window_n=ctx.window_n)
    return cands.validate(ctx.settings, ctx.con, cand, cluster, registry=ctx.registry, cfg=ctx.ecfg)


def check(ctx: Ctx, item: Any, refs: dict[str, str], tried: set) -> tuple[dict, dict]:
    """校验一条提案，返回（规整后的提案，聚类）。"""
    errs = sorted(Draft202012Validator(_schema(ctx.settings, "SearchProposal")).iter_errors(item), key=str)
    if errs:
        raise cands.Rejected("SCHEMA_INVALID", "；".join(e.message[:120] for e in errs[:3]))
    cid = refs.get(item["cluster_ref"])
    cluster = next((c for c in ctx.clusters if c["cluster_id"] == cid), None)
    if cluster is None:
        raise cands.Rejected("EVIDENCE_NOT_IN_CLUSTER", f"没有这个聚类代号：{item['cluster_ref']}")
    key = item["key"]
    if not allowed(key, cands.evolvable_keys(ctx.strategy)):
        raise cands.Rejected("NOT_WHITELISTED", f"不在可改键的白名单内：{key}")
    if key not in ctx.keys:
        cands.current_value(ctx.strategy, key)                       # 键不存在时在这里报 KEY_NOT_FOUND
        raise cands.Rejected("NO_EFFECT", f"现行配置下改 {key} 不影响这个品种的任何交易")
    item = {**item, "to": packet.normalize(ctx.keys[key], item["to"])}
    if canon(item["to"]) == canon(packet.normalize(ctx.keys[key], ctx.keys[key])):
        raise cands.Rejected("NO_CHANGE", "差异没有改变任何值")
    if (key, canon(item["to"])) in tried:
        raise cands.Rejected("DUPLICATE", "同一基线上已经试过相同的改动")
    assemble(ctx, cluster, item)
    return item, cluster


def tried_set(ctx: Ctx) -> set:
    """同一基线上试过或已选中的（键，值）。"""
    s = {(r[0], r[1]) for r in ctx.con.execute("SELECT key, to_json FROM search_trials WHERE baseline_id=?", (ctx.base_id,))}
    diffs = [json.loads(r[0]) for r in ctx.con.execute(
        "SELECT diff_json FROM research_runs WHERE baseline_id=? AND role IN ('VARIANT','CANDIDATE')", (ctx.base_id,))]
    diffs += [{d["key"]: d["to"] for d in (json.loads(r[0]).get("candidate") or {}).get("exact_diff") or []}
              for r in ctx.con.execute("SELECT body_json FROM candidates WHERE scope=? AND category='strategy_rule' AND"
                                       " base_release=?", (ctx.scope_text, queue.base_release_of(ctx.base_id)))]
    for d in diffs:
        if len(d) == 1:
            (k, v), = d.items()
            if k in ctx.keys:
                s.add((k, canon(packet.normalize(ctx.keys[k], v))))
    return s


def add_proposal(ctx: Ctx, item: Any, *, refs: dict, pid: str, tried: set, source: str, model_id: str, verified: bool, now: int,
                 search_id: str | None = None, call_id: int | None = None, import_sha: str | None = None) -> dict:
    """校验并落库一条提案。不合格的也留下，带原因。"""
    cluster, status, reason = None, "VALID", None
    try:
        item, cluster = check(ctx, item, refs, tried)
    except cands.Rejected as e:
        status, reason = "REJECTED", e.reason
    ok = isinstance(item, dict)
    key = item.get("key") if ok and isinstance(item.get("key"), str) else None
    to = canon(item["to"]) if ok and "to" in item else None
    with ctx.con:
        cur = ctx.con.execute(
            "INSERT INTO search_proposals (scope, baseline_id, dev_sha256, packet_id, search_id, call_id, source, model_id,"
            " verified, import_sha256, cluster_id, key, to_json, body_json, status, reason, created_at_utc, updated_at_utc)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (ctx.scope_text, ctx.base_id, ctx.dev_sha, pid, search_id, call_id, source, model_id, int(verified), import_sha,
             cluster["cluster_id"] if cluster else None, key if to is not None else None, to, canon(item)[:4000], status,
             reason, now, now))
    return {"proposal_id": cur.lastrowid, "status": status, "reason": reason, "key": key, "to_json": to}


def _set_proposals(con, ids: list[int], now: int, **f) -> None:
    sets = ", ".join(f"{k}=?" for k in f)
    with con:
        con.executemany(f"UPDATE search_proposals SET {sets}, updated_at_utc=? WHERE proposal_id=?",
                        [(*f.values(), now, i) for i in ids])


def pool(ctx: Ctx, tried: set, now: int) -> dict[tuple, list[dict]]:
    """草稿池：合格且还没筛选过的提案，按（键，值）归并。之后被试过的转为重复。"""
    out: dict[tuple, list[dict]] = {}
    known = {c["cluster_id"] for c in ctx.clusters}
    for r in ctx.con.execute("SELECT * FROM search_proposals WHERE scope=? AND baseline_id=? AND status='VALID'"
                             " ORDER BY proposal_id", (ctx.scope_text, ctx.base_id)).fetchall():
        k = (r["key"], r["to_json"])
        if k in tried or r["cluster_id"] not in known:
            _set_proposals(ctx.con, [r["proposal_id"]], now, status="REJECTED",
                           reason="DUPLICATE" if k in tried else "EVIDENCE_NOT_IN_CLUSTER")
            continue
        out.setdefault(k, []).append({**dict(r), "item": json.loads(r["body_json"])})
    return out


# ---------------------------------------------------------------- 运行
class Search:
    def __init__(self, ctx: Ctx, *, drafter, selector, max_trials: int | None, clock: Callable[[], float], log):
        self.ctx, self.drafter, self.selector, self.clock, self.log = ctx, drafter, selector, clock, log
        self.max_trials = min(max_trials or ctx.cfg.max_trials_per_run, ctx.cfg.max_trials_per_run)
        self.started = clock()
        self.done = self.created = 0
        self.warnings: list[dict] = []
        self.touched: list[str] = []
        self.id = "sr_" + sha([ctx.scope_text, ctx.base_id, self.started, os.getpid(), time.time_ns()])[:16]
        self._base = None

    @property
    def now(self) -> int:
        return int(self.clock())

    @property
    def base(self) -> list[dict]:
        if self._base is None:
            self._base = base_trades(self.ctx)
        return self._base

    def halt(self) -> str | None:
        """不该再开始新工作的原因。"""
        if blackout(self.ctx.cfg, self.now):
            return "BLACKOUT"
        return "TIME_BUDGET" if self.clock() - self.started >= self.ctx.cfg.max_minutes * 60 else None

    # ---- 模型
    def call(self, stage: str, provider: str, pid: str, prompt: str, fn, ok=lambda o: True) -> tuple[Any, int, str | None]:
        """调一次模型并留下完整记录。失败返回 (None, call_id, None)。"""
        t0, text, model, err, obj = time.monotonic(), None, None, None, None
        try:
            r = fn()
            text, model = r.text, r.model_id or f"{provider}:unknown"
            obj = parse_reply(text)
            if not ok(obj):
                obj = None
                raise ValueError("回复不符合 schema")
        except Exception as e:  # noqa: BLE001 — 超时、服务不可用、输出不是 JSON 都算这次调用失败
            err = f"{type(e).__name__}: {e}"[:500]
            self.log(f"{stage} 调用失败：{err}")
        with self.ctx.con:
            cur = self.ctx.con.execute(
                "INSERT INTO search_calls (search_id, stage, provider, model_id, packet_id, prompt_sha256, prompt_text, reply_text,"
                " error, seconds, created_at_utc) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (self.id, stage, provider, model, pid, sha(prompt), prompt, text, err, round(time.monotonic() - t0, 2), self.now))
        return obj, cur.lastrowid, model

    def draft(self, pid: str, body: dict, refs: dict, tried: set, have: int) -> None:
        """本机模型起草。起不来或连续失败只记警告，不拦筛选。"""
        ctx, d = self.ctx, self.ctx.cfg.drafter
        if self.drafter is None or have >= d.max_drafts or not body["clusters"]:
            return
        schema, names = draft_schema(ctx.settings, body, d.drafts_per_call), [c["ref"] for c in body["clusters"]]
        got = fails = 0
        try:
            with self.drafter as complete:
                for i in range(d.max_calls):
                    if have + got >= d.max_drafts or fails >= 3 or self.halt():
                        break
                    prompt = draft_prompt(ctx.settings, body, d.drafts_per_call, names[i % len(names)])
                    obj, call, model = self.call("DRAFT", d.provider, pid, prompt,
                                                 lambda: complete(prompt, schema, self.started_seed + i),
                                                 lambda o: isinstance(o, dict) and isinstance(o.get("proposals"), list))
                    items = obj["proposals"] if obj is not None else None
                    if items is None:
                        fails += 1
                        continue
                    fails = 0
                    for it in items[:d.drafts_per_call]:
                        r = add_proposal(ctx, it, refs=refs, pid=pid, tried=tried, source="drafter", model_id=model, verified=True,
                                         now=self.now, search_id=self.id, call_id=call)
                        got += r["status"] == "VALID"
        except Exception as e:  # noqa: BLE001 — 本机模型起不来不影响筛选模型用别的草稿继续
            self.warnings.append({"kind": "DRAFTER_UNAVAILABLE", "message": str(e)[:300]})
        else:
            if not got:
                self.warnings.append({"kind": "DRAFTER_UNAVAILABLE", "message": "本机模型没有给出任何合格草稿"})
        self.log(f"起草：{got} 条合格")

    @property
    def started_seed(self) -> int:
        return int(self.id[3:10], 16)

    def select(self, pid: str, body: dict, refs: dict, tried: set, n: int, left: dict[str, int]) -> str | None:
        """筛选模型定出要回放的改动。返回停止原因或 None。"""
        ctx = self.ctx
        groups = pool(ctx, tried, self.now)
        keyed = sorted(groups.items(), key=lambda kv: sha([kv[0][0], kv[0][1]]))       # 顺序与来源无关
        ids = {f"D{i}": k for i, (k, _) in enumerate(keyed, 1)}
        back = {v: k for k, v in refs.items()}
        drafts = [{"draft": d, **{f: groups[k][0]["item"][f] for f in ("key", "to", "eval_track", "hypothesis", "expected_tradeoff")},
                   "cluster_ref": back[groups[k][0]["cluster_id"]]} for d, k in ids.items()]
        prompt = select_prompt(ctx.settings, body, drafts, n, left)
        check_sel = Draft202012Validator(_schema(ctx.settings, "SearchSelection"))
        picks = None
        for _ in range(2):                                                            # 失败重试 1 次
            obj, call, model = self.call("SELECT", ctx.cfg.selector.provider, pid, prompt, lambda: self.selector(prompt),
                                         check_sel.is_valid)
            if obj is not None:
                picks = obj["selections"]
                break
        if picks is None:
            return "MODEL_UNAVAILABLE"
        chosen: list[tuple] = []
        for p in picks:
            if "draft" in p:
                k = ids.get(p["draft"])
            else:
                r = add_proposal(ctx, p["proposal"], refs=refs, pid=pid, tried=tried, source="selector", model_id=model,
                                 verified=True, now=self.now, search_id=self.id, call_id=call)
                k = (r["key"], r["to_json"]) if r["status"] == "VALID" else None
            if k is not None and k not in chosen:
                chosen.append(k)
        groups = pool(ctx, tried, self.now)
        left, seq = dict(left), 0
        for k in chosen:
            rows = groups.pop(k, None)
            track = rows[0]["item"]["eval_track"] if rows else None
            if rows is None or seq >= n or left[track] <= 0:
                if rows:
                    _set_proposals(ctx.con, [r["proposal_id"] for r in rows], self.now, status="NOT_SELECTED", reason="OVER_LIMIT")
                continue
            seq += 1
            left[track] -= 1
            tid = "tr_" + sha([ctx.base_id, *k])[:16]
            with ctx.con:
                ctx.con.execute(
                    "INSERT INTO search_trials (trial_id, search_id, scope, baseline_id, dev_sha256, forward_sha256, cluster_id,"
                    " track, key, to_json, seq, status, created_at_utc, updated_at_utc) VALUES (?,?,?,?,?,?,?,?,?,?,?,'SELECTED',?,?)",
                    (tid, self.id, ctx.scope_text, ctx.base_id, ctx.dev_sha, ctx.fwd_sha, rows[0]["cluster_id"], track, *k, seq,
                     self.now, self.now))
                ctx.con.executemany("UPDATE search_proposals SET status='SELECTED', trial_id=?, updated_at_utc=? WHERE proposal_id=?",
                                    [(tid, self.now, r["proposal_id"]) for r in rows])
        _set_proposals(ctx.con, [r["proposal_id"] for rows in groups.values() for r in rows], self.now, status="NOT_SELECTED",
                       reason="SELECTOR")
        self.log(f"筛选：{len(drafts)} 条草稿里定出 {seq} 个改动")
        return None if seq else "NOTHING_SELECTED"

    # ---- 回放
    def _update(self, tid: str, **f) -> None:
        with self.ctx.con:
            self.ctx.con.execute(f"UPDATE search_trials SET {', '.join(k + '=?' for k in f)}, updated_at_utc=? WHERE trial_id=?",
                                 (*f.values(), self.now, tid))

    def _run(self, r: sqlite3.Row, key: str, to: Any) -> dict:
        ctx, days = self.ctx, self.ctx.days["development"]["all"]
        strategy = ctx.registry.variant(ctx.scope.strategy_family, {key: to}, r["trial_id"][-8:])
        return bl._run(ctx.settings, ctx.con, ctx.scope, strategy, ctx.base_id, f"search:{ctx.base_id}:{r['trial_id']}", "SEARCH",
                       days[0], days[-1], risk_cfg=ctx.risk_cfg, engine_cfg=ctx.engine_cfg, allow_real_data=ctx.allow_real_data,
                       variant=Perturbation(r["trial_id"], r["track"], "search", {key: to}), keep="ledger")

    def step(self, r: sqlite3.Row) -> None:
        """把一次尝试往前推一段：开发段 → 向前验证 → 候选。每段完成都落库，中断后从断点接着。"""
        ctx, tid, track = self.ctx, r["trial_id"], r["track"]
        key, to = r["key"], json.loads(r["to_json"])
        power = ctx.rcfg.power
        if r["status"] == "SELECTED":
            self.log(f"回放 {key} → {canon(to)}（{track}）")
            d = dev_result(ctx, self._run(r, key, to)["run_id"], self.base)
            bad = dev_gate(track, d, power)
            self._update(tid, dev_json=canon(d), status="DEV_REJECTED" if bad else "DEV_PASSED", reason=",".join(bad) or None)
            self.done += 1
        elif r["status"] == "DEV_PASSED":
            diff = [{"target": "strategy_config", "key": key, "from": ctx.keys[key], "to": to}]
            cid = cands.candidate_id(ctx.scope_text, "strategy_rule", diff)
            seen = ctx.con.execute("SELECT 1 FROM research_runs WHERE run_id=?", (f"cand:{ctx.base_id}:{cid}",)).fetchone()
            if seen is None and budget(ctx)["forward_left"] <= 0:
                self._update(tid, status="FORWARD_BUDGET_EXHAUSTED", reason="FORWARD_BUDGET")
                return
            self.log(f"向前验证 {key} → {canon(to)}")
            eff, _ = queue.replay_effect(ctx.settings, ctx.con, ctx.scope, ctx.registry, ctx.base, cid, track, {key: to},
                                         research_cfg=ctx.rcfg, risk_cfg=ctx.risk_cfg, engine_cfg=ctx.engine_cfg,
                                         allow_real_data=ctx.allow_real_data, searched=True)
            seg = eff["segments"].get("forward_validation")
            bad = ["NO_FORWARD_DAYS"] if seg is None else forward_gate(track, seg, power)
            self._update(tid, forward_json=canon(eff), status="FORWARD_REJECTED" if bad else "PASSED", reason=",".join(bad) or None)
        elif r["status"] == "PASSED":
            self.promote(r, key, to)

    def promote(self, r: sqlite3.Row, key: str, to: Any) -> None:
        ctx, tid = self.ctx, r["trial_id"]
        rows = [dict(x) for x in ctx.con.execute("SELECT source, model_id, verified, cluster_id, body_json FROM search_proposals"
                                                 " WHERE trial_id=? ORDER BY proposal_id", (tid,))]
        cluster = next((c for c in ctx.clusters if c["cluster_id"] == r["cluster_id"]), None)
        try:
            if cluster is None:
                raise cands.Rejected("EVIDENCE_NOT_IN_CLUSTER", "支撑它的聚类已不在开发段聚类里")
            cand = assemble(ctx, cluster, {**json.loads(rows[0]["body_json"]), "to": to})
        except cands.Rejected as e:
            self._update(tid, status="ERROR", reason=e.reason)
            return
        sel = ctx.con.execute("SELECT model_id FROM search_calls WHERE search_id=? AND stage='SELECT' AND error IS NULL"
                              " ORDER BY call_id DESC LIMIT 1", (r["search_id"],)).fetchone()
        origins = sorted({(x["source"], x["model_id"], bool(x["verified"])) for x in rows})
        meta = {"source": "search", "cluster_id": cluster["cluster_id"], "mechanism_key": cands.mechanism_key(cluster),
                "evolve_id": r["search_id"], "trial_id": tid, "counter_share": cluster["counter_share"],
                "bucket_share": cluster["bucket"]["share"], "bucket_top": cluster["bucket"]["top"], "group_id": None,
                "group_scopes": None, "pooled_eligible": False, "fixture": ctx.fixture, "prior_failure": None,
                "model_id": ",".join(sorted({m for _, m, _ in origins})), "selected_by": sel[0] if sel else None,
                "origins": [{"source": s, "model_id": m, "verified": v} for s, m, v in origins]}
        saved = cands.save(ctx.settings, ctx.con, cand, meta, out_dir=self.candidates_dir, now=self.now)
        queue.enqueue(ctx.con, cand, meta, now=self.now)
        eff = json.loads(r["forward_json"])
        with ctx.con:
            ctx.con.execute("UPDATE candidate_queue SET effect_json=?, updated_at_utc=? WHERE candidate_id=?",
                            (canon(eff), self.now, cand["candidate_id"]))
            if saved["action"] != "UNCHANGED":
                cands.ledger(ctx.con, cand["candidate_id"], ctx.scope_text, cand["eval_track"], "DEV_ATTEMPT", now=self.now,
                             detail={"run_id": eff["run_id"], "mean_diff_per_day": eff["mean_diff_per_day"], "trial_id": tid})
        self._update(tid, status="CANDIDATE", candidate_id=cand["candidate_id"])
        self.created += 1

    candidates_dir: Path | None = None

    def drain(self) -> str | None:
        """处理所有没走完的尝试，先走完已经开始的。返回停止原因或 None。"""
        ctx = self.ctx
        skip: set[str] = set()
        while True:
            rows = ctx.con.execute(
                "SELECT * FROM search_trials WHERE scope=? AND baseline_id=? AND status IN ('SELECTED','DEV_PASSED','PASSED')"
                " ORDER BY CASE status WHEN 'PASSED' THEN 0 WHEN 'DEV_PASSED' THEN 1 ELSE 2 END, created_at_utc, seq",
                (ctx.scope_text, ctx.base_id)).fetchall()
            r = next((x for x in rows if x["trial_id"] not in skip), None)
            if r is None:
                return None
            if r["status"] == "PASSED" and self.created >= ctx.ecfg.max_candidates_per_family:
                skip.add(r["trial_id"])                                               # 名额用完，下次再写
                continue
            if r["status"] == "SELECTED":
                if self.done >= self.max_trials:
                    return "RUN_BUDGET"
                if trials_used(ctx.con, ctx.scope_text, ctx.dev_sha)[r["track"]] >= ctx.cfg.max_trials_per_track:
                    self._update(r["trial_id"], status="ABANDONED", reason="TRACK_BUDGET")
                    continue
            if r["status"] != "PASSED":
                why = self.halt()
                if why:
                    return why
                if not ops_state.acquire(ctx.con, lock_name(ctx.scope_text), LOCK_TTL, self.now):
                    return "LOCK_LOST"
            if r["trial_id"] not in self.touched:
                self.touched.append(r["trial_id"])
            self.step(r)

    def open_trials(self) -> dict[str, int]:
        n = dict(self.ctx.con.execute("SELECT track, COUNT(*) FROM search_trials WHERE scope=? AND baseline_id=? AND"
                                      " status='SELECTED' GROUP BY 1", (self.ctx.scope_text, self.ctx.base_id)).fetchall())
        return {t: n.get(t, 0) for t in STRATEGY_TRACKS}

    def main(self) -> str:
        ctx = self.ctx
        with ctx.con:                                                                 # 旧基线上没做完的不再做，也不计数
            ctx.con.execute("UPDATE search_trials SET status='ABANDONED', reason='BASE_REPLACED', updated_at_utc=? WHERE scope=?"
                            " AND baseline_id<>? AND status IN ('SELECTED','DEV_PASSED','PASSED')",
                            (self.now, ctx.scope_text, ctx.base_id))
        why = self.drain()                                                            # 先做完上次留下的
        if why:
            return why
        n = self.max_trials - self.done
        if n <= 0:
            return "RUN_BUDGET"
        left = budget(ctx)["trials_left"]
        if not any(left.values()):
            return "SEARCH_BUDGET_EXHAUSTED"
        if self.halt():
            return self.halt()
        pid, body, refs = build_packet(ctx, self.base)
        packet.store(ctx.con, pid, ctx.scope_text, ctx.base_id, ctx.dev_sha, body, refs, self.now)
        tried = tried_set(ctx)
        self.draft(pid, body, refs, tried, sum(len(v) for v in pool(ctx, tried, self.now).values()))
        if self.halt():
            return self.halt()
        why = self.select(pid, body, refs, tried, n, left)
        return why or self.drain() or "SELECTION_DONE"


def lock_name(scope_text: str) -> str:
    return f"evolve_search:{scope_text}"


def blackout(cfg: SearchConfig, now: int) -> bool:
    t = S.et(now)
    return S.is_trading_day(t.date()) and cfg.blackout_et[0] <= t.strftime("%H:%M") < cfg.blackout_et[1]


def _lock(con, name: str, now: int) -> bool:
    """拿锁。持有者是本机上已经退出的进程时直接接管，中断后不必等锁过期。"""
    if ops_state.acquire(con, name, LOCK_TTL, now):
        return True
    r = con.execute("SELECT holder FROM ops_locks WHERE name=?", (name,)).fetchone()
    host, _, pid = (r[0] if r else "").rpartition(":")
    if host != ops_state.holder().rpartition(":")[0] or not pid.isdigit():
        return False
    try:
        os.kill(int(pid), 0)                                                          # 只探测，不发信号
        return False
    except ProcessLookupError:
        ops_state.release(con, name, r[0])
        return ops_state.acquire(con, name, LOCK_TTL, now)
    except PermissionError:
        return False


def run(settings: Settings, con: sqlite3.Connection, scope: Scope, registry, *, cfg: SearchConfig, ecfg: EvolveConfig,
        rcfg: ResearchConfig, risk_cfg, engine_cfg, selector, drafter=None, allow_real_data: bool = False,
        max_trials: int | None = None, clock: Callable[[], float] = time.time, log=lambda m: None, out_dir: Path | None = None,
        candidates_dir: Path | None = None) -> dict:
    """运行一次搜索。drafter 是给出 (prompt, schema, seed) → Reply 的上下文管理器；selector 是 prompt → Reply。"""
    text, now = str(scope), int(clock())
    if blackout(cfg, now):
        return {"ok": True, "scope": text, "status": "BLACKOUT", "stop_reason": "BLACKOUT", "trials": [], "candidates": [], "warnings": []}
    if not _lock(con, lock_name(text), now):
        return {"ok": True, "scope": text, "status": "LOCKED", "stop_reason": "LOCKED", "trials": [], "candidates": [], "warnings": []}
    try:
        ctx = context(settings, con, scope, registry, cfg=cfg, ecfg=ecfg, rcfg=rcfg, risk_cfg=risk_cfg, engine_cfg=engine_cfg,
                      allow_real_data=allow_real_data)
        s = Search(ctx, drafter=drafter, selector=selector, max_trials=max_trials, clock=clock, log=log)
        s.candidates_dir = candidates_dir
        with con:
            con.execute("INSERT INTO search_runs (search_id, scope, baseline_id, dev_sha256, forward_sha256, config_version, status,"
                        " created_at_utc, updated_at_utc) VALUES (?,?,?,?,?,?,'RUNNING',?,?)",
                        (s.id, text, ctx.base_id, ctx.dev_sha, ctx.fwd_sha, cfg.version, now, now))
        try:
            why = s.main()
        except BaseException as e:
            with con:
                con.execute("UPDATE search_runs SET status='DONE', stop_reason=?, updated_at_utc=? WHERE search_id=?",
                            (f"ERROR:{type(e).__name__}", s.now, s.id))
            raise
        out = summarize(ctx, s, why)
        with con:
            con.execute("UPDATE search_runs SET status='DONE', stop_reason=?, summary_json=?, updated_at_utc=? WHERE search_id=?",
                        (why, canon({k: out[k] for k in ("status", "trials", "candidates", "budget", "warnings")}), s.now, s.id))
        out["reports"] = write_report(settings, out, out_dir)
        return out
    finally:
        ops_state.release(con, lock_name(text))


def dry_run(ctx: Ctx) -> dict:
    """只组装输入包和两份提示词：不写库、不调用模型、不回放。"""
    pid, body, _ = build_packet(ctx, base_trades(ctx))
    b = budget(ctx)
    d = ctx.cfg.drafter
    return {"ok": True, "scope": ctx.scope_text, "status": "DRY_RUN", "packet_id": pid, "packet": body, "budget": b,
            "draft_prompt": draft_prompt(ctx.settings, body, d.drafts_per_call, body["clusters"][0]["ref"] if body["clusters"] else None),
            "select_prompt": select_prompt(ctx.settings, body, [], ctx.cfg.max_trials_per_run, b["trials_left"])}


# ---------------------------------------------------------------- 统计与报告
def funnel(con: sqlite3.Connection, scope_text: str) -> list[dict]:
    """各来源、模型的漏斗。同一改动由几个来源提出时各记一次。含向前验证结果，只给人看，不进提示词。"""
    out = {}
    for r in con.execute("SELECT p.source, p.model_id, p.verified, p.status, t.status AS ts, t.dev_json IS NOT NULL AS played"
                         " FROM search_proposals p LEFT JOIN search_trials t USING (trial_id) WHERE p.scope=?", (scope_text,)):
        f = out.setdefault((r["source"], r["model_id"]), {"source": r["source"], "model_id": r["model_id"],
                                                          "verified": bool(r["verified"]), **dict.fromkeys(FUNNEL, 0)})
        f["proposed"] += 1
        f["valid"] += r["status"] != "REJECTED"
        f["selected"] += r["status"] == "SELECTED"
        f["dev_passed"] += bool(r["played"]) and r["ts"] not in ("DEV_REJECTED", "ABANDONED")
        f["forward_passed"] += r["ts"] in ("PASSED", "CANDIDATE")
        f["candidates"] += r["ts"] == "CANDIDATE"
    return [out[k] for k in sorted(out)]


def stats(con: sqlite3.Connection, scope_text: str, base: dict | None, cfg: SearchConfig) -> dict:
    """台账统计用：搜索尝试和向前验证的累计与余额，加各模型漏斗。"""
    out = {"funnel": funnel(con, scope_text), "trials_used": dict.fromkeys(STRATEGY_TRACKS, 0), "forward_views": 0}
    if base is not None:
        out["trials_used"] = trials_used(con, scope_text, _segment_sha(con, base["registry_id"], splits.DEVELOPMENT))
        out["forward_views"] = forward_views(con, scope_text, _segment_sha(con, base["registry_id"], splits.FORWARD))
    out["trials_left"] = {t: max(0, cfg.max_trials_per_track - n) for t, n in out["trials_used"].items()}
    out["forward_left"] = max(0, cfg.max_forward_checks - out["forward_views"])
    return out


def min_detectable(settings: Settings, scope_text: str) -> float | None:
    """阶段 5 功效报告里现有确认数据可检验的最小效应（R／日）。报告不在时为空。"""
    p = Path(settings.project_root) / "reports" / f"baseline_power_{scope_text.replace(':', '_')}.json"
    try:
        return float(json.loads(p.read_text(encoding="utf-8"))["availability"]["min_testable_delta"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def summarize(ctx: Ctx, s: Search, why: str) -> dict:
    con, trials = ctx.con, []
    mde = min_detectable(ctx.settings, ctx.scope_text)
    for r in con.execute("SELECT * FROM search_trials WHERE scope=? AND (search_id=? OR trial_id IN (%s)) ORDER BY created_at_utc, seq"
                         % ",".join("?" * len(s.touched)), (ctx.scope_text, s.id, *s.touched)).fetchall():
        fwd = json.loads(r["forward_json"])["segments"].get("forward_validation") if r["forward_json"] else None
        trials.append({"trial_id": r["trial_id"], "key": r["key"], "from": ctx.keys.get(r["key"]), "to": json.loads(r["to_json"]),
                       "track": r["track"], "status": r["status"], "reason": r["reason"], "candidate_id": r["candidate_id"],
                       "origins": [f"{x[0]}/{x[1]}" for x in con.execute(
                           "SELECT DISTINCT source, model_id FROM search_proposals WHERE trial_id=? ORDER BY 1, 2", (r["trial_id"],))],
                       "dev": json.loads(r["dev_json"]) if r["dev_json"] else None, "forward": fwd,
                       "below_detectable": None if fwd is None or mde is None else fwd["mean_diff_per_day"] < mde})
    made = [t for t in trials if t["status"] == "CANDIDATE"]
    st = ("SEARCH_BUDGET_EXHAUSTED" if why == "SEARCH_BUDGET_EXHAUSTED" and not trials else "CANDIDATES" if made else "NO_CANDIDATE")
    rej = dict(con.execute("SELECT reason, COUNT(*) FROM search_proposals WHERE search_id=? AND status='REJECTED' GROUP BY 1",
                           (s.id,)).fetchall())
    calls = [dict(x) for x in con.execute("SELECT stage, provider, model_id, COUNT(*) AS calls, SUM(error IS NOT NULL) AS failed,"
                                          " ROUND(SUM(seconds),1) AS seconds FROM search_calls WHERE search_id=? GROUP BY 1,2,3", (s.id,))]
    return {"ok": True, "scope": ctx.scope_text, "status": st, "stop_reason": why, "search_id": s.id, "baseline_id": ctx.base_id,
            "started_at_utc": int(s.started), "minutes": round((s.clock() - s.started) / 60, 1), "replayed": s.done, "trials": trials,
            "candidates": [t["candidate_id"] for t in made], "rejected": rej, "calls": calls, "funnel": funnel(con, ctx.scope_text),
            "budget": budget(ctx), "min_detectable": mde, "warnings": s.warnings, "fixture": ctx.fixture, "config_version": ctx.cfg.version}


def _n(x, nd=4) -> str:
    return "—" if x is None else f"{x:+.{nd}f}"


def render(o: dict) -> str:
    b, mde = o["budget"], o["min_detectable"]
    lines = [f"# 模型提案搜索 {o['scope']}", "",
             f"- 结果：`{o['status']}`　停止原因：`{o['stop_reason']}`　搜索：`{o['search_id']}`　基线：`{o['baseline_id']}`"
             + ("　**FIXTURE**" if o["fixture"] else ""),
             f"- 本次回放 {o['replayed']} 个改动，用时 {o['minutes']} 分钟",
             "- 累计尝试：" + "，".join(f"{t} {n} 次（余 {b['trials_left'][t]}）" for t, n in b["trials_used"].items())
             + f"；向前验证段已看 {b['forward_views']} 次（余 {b['forward_left']}）",
             "- 现有确认窗可检出的最小效应：" + ("未知（没有功效报告）" if mde is None else f"{mde:.3f} R／日"), "",
             "这些结果来自反复挑选的过程，不是盈利证据。候选要经独立评测、影子和人工批准才会生效。", ""]
    lines += [f"> 警告 `{w['kind']}`：{w['message']}" for w in o["warnings"]] + ([""] if o["warnings"] else [])
    lines += ["## 尝试", ""]
    if o["trials"]:
        lines += ["| 改动 | 轨道 | 来源 | 开发段日差 | 置信下界 | 成交（候选／基线） | 向前验证日差 | 状态 |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for t in o["trials"]:
            d, f = t["dev"] or {}, t["forward"] or {}
            lines.append(f"| `{t['key']}`：{canon(t['from'])} → {canon(t['to'])} | {t['track']} | {'、'.join(t['origins'])} |"
                         f" {_n(d.get('mean_diff_per_day'))} | {_n(d.get('lower_bound'))} |"
                         f" {d.get('candidate_trades', '—')}／{d.get('base_trades', '—')} | {_n(f.get('mean_diff_per_day'))} |"
                         f" {t['status']}{'（' + t['reason'] + '）' if t['reason'] else ''}"
                         f"{'；现有确认窗检不出' if t['below_detectable'] else ''} |")
    else:
        lines.append("没有回放任何改动。")
    lines += ["", "## 各模型的贡献（累计）", "", "| 来源 | 模型 | 提案 | 合格 | 入选 | 过开发段 | 过向前验证 | 候选 |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    lines += [f"| {f['source']} | {f['model_id']}{'' if f['verified'] else '（未经核实）'} | " + " | ".join(str(f[k]) for k in FUNNEL) + " |"
              for f in o["funnel"]]
    lines += ["", "## 本次模型调用", ""]
    lines += [f"- {c['stage']} `{c['model_id'] or c['provider']}`：{c['calls']} 次，失败 {c['failed']} 次，共 {c['seconds']} 秒" for c in o["calls"]] or ["没有调用模型。"]
    if o["rejected"]:
        lines += ["", "不合格的提案：" + "、".join(f"`{k}` {v}" for k, v in sorted(o["rejected"].items()))]
    return "\n".join(lines) + "\n"


def write_report(settings: Settings, o: dict, out_dir: Path | None = None) -> dict:
    d = Path(out_dir) if out_dir else Path(settings.project_root) / "reports" / "evolve"
    d.mkdir(parents=True, exist_ok=True)
    stem = f"search_{o['scope'].replace(':', '_')}_{S.et(o['started_at_utc']):%Y-%m-%d}_{o['search_id'][3:11]}"
    md, js = d / f"{stem}.md", d / f"{stem}.json"
    md.write_text(render(o), encoding="utf-8")
    js.write_text(json.dumps(o, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return {"markdown": str(md), "json": str(js)}

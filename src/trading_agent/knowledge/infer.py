"""规则表推理器。用来检验规则表自洽、优先级生效、测试用例可复现；2026-12-08 起也被人工轨计划预检调用。

它不是策略：输入是一个特征字典（测试用例里的合成特征，或 knowledge/inputs.py 由 Python 算出的预检输入），
本身不读 K 线，不产生订单意图。预检只对登记的规则子集求值，只用 fired 和 insufficient 生成提醒，不用总结论。

求值顺序 RISK > CONTEXT > SETUP > TRIGGER > EXECUTION，层内按 priority、再按 ID。结论：
1. 任何 FORBID_ALL 命中 → NO_TRADE（明确的禁止优先于一切）。
2. RISK 或 CONTEXT 层有规则缺必需输入 → INSUFFICIENT_INPUT（风险和背景没法判断时不给入场）。
3. 有入场候选但全部被禁止 → NO_TRADE，并列出 blocked_by。
4. 有 WAIT 命中 → WAIT。
5. 只剩一个方向 → LONG 或 SHORT；两个方向都有 → WAIT（互相矛盾）；没有候选 → WAIT。
持仓管理另给：有 EXIT 命中为 EXIT，否则有 HOLD 为 HOLD，否则 NONE。FLAG 规则命中时给出纪律标记。
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Iterable, Mapping

from .expr import ExprError, MissingInput, evaluate

LAYERS = ("RISK", "CONTEXT", "SETUP", "TRIGGER", "EXECUTION")
_SIDES = {"ENTER_LONG": "LONG", "ENTER_SHORT": "SHORT"}
_FORBID = {"FORBID_LONG": {"LONG"}, "FORBID_SHORT": {"SHORT"}, "FORBID_ALL": {"LONG", "SHORT"}}


@dataclass
class Decision:
    decision: str
    management: str = "NONE"
    fired: list[str] = field(default_factory=list)
    blocked_by: list[str] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    insufficient: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _order(rule: Mapping) -> tuple:
    return (LAYERS.index(rule["layer"]), rule.get("priority", 999), rule["id"])


def _present(features: Mapping[str, Any], name: str) -> bool:
    return name in features and features[name] is not None


def decide(rules: Iterable[Mapping], features: Mapping[str, Any]) -> Decision:
    fired, insufficient = [], []
    for r in sorted(rules, key=_order):
        if not all(_present(features, n) for n in r["required_inputs"]):
            insufficient.append(r)
            continue
        thr = {}
        for k, v in (r.get("thresholds") or {}).items():
            if not isinstance(v, dict) or not isinstance(v.get("value"), (int, float)):
                raise ExprError(f"{r['id']} 的阈值 {k} 必须是带 value 的阈值对象")
            thr[k] = v["value"]
        try:
            ok = all(bool(evaluate(e, features, thr)) for e in [*r.get("preconditions", []), *r["trigger"]])
        except MissingInput:
            insufficient.append(r)
            continue
        except (TypeError, ZeroDivisionError) as e:
            raise ExprError(f"{r['id']} 求值失败：{e}") from None
        if ok:
            fired.append(r)

    out = Decision(decision="WAIT", fired=[r["id"] for r in fired], insufficient=[r["id"] for r in insufficient],
                   flags=sorted({r["flag"] for r in fired if r["action"] == "FLAG"}))
    acts = {r["action"] for r in fired}
    out.management = "EXIT" if "EXIT" in acts else "HOLD" if "HOLD" in acts else "NONE"

    forbid_all = [r["id"] for r in fired if r["action"] == "FORBID_ALL"]
    if forbid_all:
        out.decision, out.blocked_by = "NO_TRADE", forbid_all
        return out
    if any(r["layer"] in ("RISK", "CONTEXT") for r in insufficient):
        out.decision = "INSUFFICIENT_INPUT"
        return out
    candidates = {_SIDES[r["action"]] for r in fired if r["action"] in _SIDES}
    forbidden: set[str] = set()
    blockers = []
    for r in fired:
        sides = _FORBID.get(r["action"], set())
        if sides & candidates:
            blockers.append(r["id"])
        forbidden |= sides
    allowed = candidates - forbidden
    if candidates and not allowed:
        out.decision, out.blocked_by = "NO_TRADE", blockers
    elif "WAIT" in acts:
        out.decision = "WAIT"
    elif len(allowed) == 1:
        out.decision = next(iter(allowed))
    else:
        out.decision = "WAIT"
    return out

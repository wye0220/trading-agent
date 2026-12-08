"""知识库：schema、校验器、表达式、推理器。

这里的知识库是测试用的合成样例（书、章节、规则都是虚构的），只用来驱动校验逻辑，不代表 Brooks 原书内容。
"""
import copy
import hashlib
import json
import shutil
import sqlite3

import pytest
import yaml

import helpers as H
from trading_agent.knowledge import expr, infer, load, validate
from trading_agent.knowledge.loader import context_summary

REAL = H.PROJECT / "docs" / "knowledge" / "brooks"
VAL = {"logic": "UNCHECKED", "source_fidelity": "UNREVIEWED", "effectiveness": "UNVALIDATED",
       "reproducibility": "UNCHECKED", "generalization": "UNVALIDATED", "evidence": []}
REF = {"book": "ZZ", "chapter": "1", "locator": {"kind": "page", "value": "10"}, "quote": "synthetic test quote"}
PROV = {"origin": "BOOK", "refs": [REF]}


def rule(rid, layer, inputs, trigger, action, thresholds=None, **kw):
    return {"id": rid, "version": 1, "name": f"测试规则 {rid}", "objective": "测试", "layer": layer, "priority": 10,
            "required_inputs": inputs, "context": "合成", "preconditions": [], "trigger": trigger, "action": action,
            "invalidation": [], "exceptions": [], "risk": "无", "expected_outcome": "测试", "thresholds": thresholds or {},
            "provenance": PROV, "validation": dict(VAL), **kw}


P2T = {"unit": "R", "basis": "PARAMETER_TO_TEST"}
RULES = [
    rule("R-RISK-001", "RISK", ["daily_loss_r"], ["daily_loss_r >= thr.max_daily_loss_r"], "FORBID_ALL",
         {"max_daily_loss_r": {"value": 2, **P2T}}),
    rule("R-CTX-001", "CONTEXT", ["always_in", "reversal_confirmed"],
         ["always_in == 'BEAR' and not reversal_confirmed"], "FORBID_LONG"),
    rule("R-SET-001", "SETUP", ["always_in", "h_count"], ["always_in == 'BULL' and h_count >= thr.min_h"], "ENTER_LONG",
         {"min_h": {"value": 2, "unit": "legs", "basis": "AUTHOR_STATED", "source": REF}}),
    rule("R-SET-002", "SETUP", ["always_in", "reversal_confirmed", "h_count"],
         ["always_in == 'BEAR' and reversal_confirmed and h_count >= thr.min_h"], "ENTER_LONG",
         {"min_h": {"value": 2, "unit": "legs", "basis": "PARAMETER_TO_TEST"}}),
    rule("R-EXE-001", "EXECUTION", ["in_position", "exit_requested", "stop_hit", "target_hit"],
         ["in_position and exit_requested and not stop_hit and not target_hit"], "FLAG", flag="EARLY_EXIT"),
]
UNIT = {"id": "KU-AID-ZZ-001", "version": 1, "name": "测试单元", "type": "PRINCIPLE", "category": "ALWAYS_IN",
        "definition": "合成定义", "principle": "合成", "problem_solved": "合成", "preconditions": [],
        "observable_evidence": ["合成"], "usage": "合成", "applicable": [], "not_applicable": [], "common_errors": [],
        "counterexamples": [], "provenance": PROV, "evidence_type": "AUTHOR_ASSERTION", "open_questions": [],
        "strategy_spec_refs": ["strategy-spec#4.7"]}
SETUP = {"id": "S-001", "version": 1, "name": "测试 Setup", "category": "TREND_CONTINUATION", "market_context": "合成",
         "setup_conditions": ["合成"], "entry_zone": "合成", "entry_trigger": "合成", "entry_price_calc": "合成",
         "stop_loss_calc": "合成", "take_profit_calc": "合成", "trailing_stop_rules": [],
         "position_sizing": {"method": "FIXED_ONE_CONTRACT_RESEARCH"}, "invalidation": [], "reentry_conditions": [],
         "max_attempts": "thr.max_attempts", "no_trade_conditions": ["R-RISK-001", "R-CTX-001"],
         "rules": ["R-RISK-001", "R-CTX-001", "R-SET-001"],
         "thresholds": {"max_attempts": {"value": 2, "unit": "次", "basis": "PARAMETER_TO_TEST"}},
         "provenance": PROV, "quant_features": [],
         "backtest_params": {"timeframes": ["5m"], "session": "RTH", "notes": "未运行"},
         "backtest_results": "NOT_RUN", "validation": dict(VAL)}

BASE = {"daily_loss_r": 0, "always_in": "BULL", "reversal_confirmed": False, "h_count": 2}


def case(target, cat, scope, features, decision, n=1, **exp):
    return {"id": f"T-{target}-{cat}-{n:02d}", "target": target, "category": cat, "description": "合成",
            "data_origin": "SYNTHETIC", "scope_rules": scope, "features": features,
            "expected": {"decision": decision, **exp}}


S3 = ["R-RISK-001", "R-CTX-001", "R-SET-001"]
TESTS = [
    case("R-RISK-001", "NORMAL", S3, {**BASE, "daily_loss_r": 3}, "NO_TRADE", blocked_by=["R-RISK-001"]),
    case("R-RISK-001", "BOUNDARY", S3, {**BASE, "daily_loss_r": 2}, "NO_TRADE"),
    case("R-RISK-001", "COUNTER", S3, {**BASE, "daily_loss_r": 1.75}, "LONG"),
    case("R-RISK-001", "CONFLICT", S3, {**BASE, "daily_loss_r": 5, "h_count": 3}, "NO_TRADE"),
    case("R-RISK-001", "MISSING", S3, {k: v for k, v in BASE.items() if k != "daily_loss_r"}, "INSUFFICIENT_INPUT"),
    case("R-CTX-001", "NORMAL", ["R-CTX-001", "R-SET-002"], {**BASE, "always_in": "BEAR"}, "WAIT"),
    case("R-CTX-001", "BOUNDARY", ["R-CTX-001", "R-SET-002"], {**BASE, "always_in": "BEAR", "reversal_confirmed": True},
         "LONG"),
    case("R-CTX-001", "COUNTER", ["R-CTX-001", "R-SET-001"], BASE, "LONG"),
    case("R-CTX-001", "CONFLICT", ["R-CTX-001", "R-SET-001", "R-SET-002"],
         {**BASE, "always_in": "BEAR", "reversal_confirmed": False}, "WAIT"),
    case("R-CTX-001", "MISSING", ["R-CTX-001", "R-SET-001"], {"always_in": "BULL", "h_count": 2}, "INSUFFICIENT_INPUT"),
    case("S-001", "NORMAL", S3, BASE, "LONG", fired=["R-SET-001"]),
    case("S-001", "BOUNDARY", S3, {**BASE, "h_count": 1}, "WAIT"),
    case("S-001", "COUNTER", S3, {**BASE, "always_in": "BEAR"}, "WAIT"),
    case("S-001", "CONFLICT", S3, {**BASE, "daily_loss_r": 2}, "NO_TRADE"),
    case("S-001", "MISSING", S3, {"daily_loss_r": 0, "always_in": "BULL", "reversal_confirmed": False}, "WAIT"),
]

SKILL_MD = "\n".join(f"## {s}\n内容\n" for s in (
    "Skill Name", "Description", "Activation Conditions", "Required Inputs", "Knowledge Dependencies",
    "Execution Steps", "Decision Rules", "Constraints", "Output Schema", "Test Cases", "Failure Modes"))
PROMPT_MD = "\n".join(f"## {s}\n内容\n" for s in (
    "Role", "Mission", "Scope", "Required Inputs", "Knowledge Retrieval", "Core Principles", "Decision Framework",
    "Execution Workflow", "Priority Rules", "Hard Constraints", "Risk Management", "Exception Handling",
    "Output Format", "Self-Review", "Feedback Loop"))
SKILL_SCHEMA = {"$schema": "https://json-schema.org/draft/2020-12/schema",
                "allOf": [{"$ref": "trading-agent/knowledge/skill_output.schema.json"}],
                "properties": {"skill": {"const": "demo"}}}


def write_jsonl(p, items):
    p.write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items), encoding="utf-8")


@pytest.fixture
def kb(tmp_path):
    """一个能通过校验的合成知识库，外加一本假的原书文件。"""
    d = tmp_path / "kb"
    shutil.copytree(REAL, d)
    books = tmp_path / "books"
    books.mkdir()
    (books / "zz.txt").write_bytes(b"synthetic book for tests")
    sha = hashlib.sha256(b"synthetic book for tests").hexdigest()
    src = yaml.safe_load((d / "SOURCES.yaml").read_text(encoding="utf-8"))
    src["books"] = []                              # 只用合成的书，不依赖真实原书文件
    src["books"].append({"code": "ZZ", "title": "Synthetic", "author": "Test", "edition": None, "isbn": None,
                         "status": "REGISTERED", "file": "zz.txt", "sha256": sha, "locator_kind": "page"})
    src["books"].append({"code": "YY", "title": "Unregistered", "author": "Test", "edition": None, "isbn": None,
                         "status": "NOT_REGISTERED", "file": None, "sha256": None, "locator_kind": None})
    (d / "SOURCES.yaml").write_text(yaml.safe_dump(src, allow_unicode=True), encoding="utf-8")
    prog = yaml.safe_load((d / "PROGRESS.yaml").read_text(encoding="utf-8"))
    prog["books"] = {}
    prog["books"]["ZZ"] = {"chapters": [{"id": "1", "title": "合成", "status": "PROCESSED"},
                                        {"id": "2", "title": "合成", "status": "UNPROCESSED"}]}
    prog["books"]["YY"] = {"chapters": []}
    (d / "PROGRESS.yaml").write_text(yaml.safe_dump(prog, allow_unicode=True), encoding="utf-8")
    (d / "SOURCE_INDEX.md").write_text((d / "SOURCE_INDEX.md").read_text(encoding="utf-8") + "\n| `ZZ` | 合成 |\n| `YY` | 合成 |\n",
                                       encoding="utf-8")
    edit_yaml(d / "kb.yaml", lambda m: m.update(version="0.1.0"))     # 变更记录也换成合成的，不依赖真实条目
    (d / "CHANGELOG.md").write_text("# 变更记录\n\n```yaml\n" + yaml.safe_dump(
        {"version": "0.1.0", "date": "2026-12-06", "changes": [{"id": "FRAMEWORK", "kind": "STRUCTURAL"}],
         "reason": "合成", "evidence": [{"kind": "STRUCTURAL", "ref": "tests"}]}, allow_unicode=True) + "```\n",
                                    encoding="utf-8")
    (d / "ARCHIVE.jsonl").write_text("", encoding="utf-8")          # 归档也清空：真实归档指向的条目在夹具里不存在
    for name in ("KNOWLEDGE_MAP.md", "MENTAL_MODELS.md", "CONFLICT_MATRIX.md", "VALIDATION_REPORT.md"):
        (d / name).unlink(missing_ok=True)       # 这些综合文档引用真实条目，夹具里不存在
    write_jsonl(d / "KNOWLEDGE_BASE.jsonl", [UNIT])
    (d / "DECISION_RULES.yaml").write_text(yaml.safe_dump({"rules": RULES}, allow_unicode=True), encoding="utf-8")
    (d / "SETUPS.yaml").write_text(yaml.safe_dump({"setups": [SETUP]}, allow_unicode=True), encoding="utf-8")
    write_jsonl(d / "TEST_CASES.jsonl", TESTS)
    (d / "MASTER_SYSTEM_PROMPT.md").write_text(PROMPT_MD + "\n引用 R-RISK-001。\n", encoding="utf-8")
    (d / "EXECUTION_WORKFLOW.md").write_text("流程\n", encoding="utf-8")
    sk = d / "SKILLS"
    if sk.exists():
        shutil.rmtree(sk)
    (sk / "demo").mkdir(parents=True)
    (sk / "demo" / "SKILL.md").write_text(SKILL_MD, encoding="utf-8")
    (sk / "demo" / "output.schema.json").write_text(json.dumps(SKILL_SCHEMA), encoding="utf-8")
    return d


def run(d, **kw):
    _, f = validate(d, project_root=H.PROJECT, **kw)
    return f


def cats(findings):
    return {x.category for x in findings}


def edit_yaml(p, fn):
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    fn(data)
    p.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")


def edit_jsonl(p, fn):
    items = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    items = fn(items) or items
    write_jsonl(p, items)


# ---------------------------------------------------------------- 仓库里的知识库
def test_repo_knowledge_base_is_valid():
    k, f = validate(REAL, project_root=H.PROJECT)
    assert f == [], [x.to_dict() for x in f]
    assert k.version.startswith(k.meta["version"] + "+")


def test_repo_has_no_book_files_and_unregistered_books_have_no_entries():
    assert not [p for p in REAL.rglob("*") if p.suffix.lower() in (".pdf", ".epub", ".mobi", ".azw3")]
    k = load(REAL)
    unregistered = {b["code"] for b in k.sources["books"] if b["status"] != "REGISTERED"}
    for e in [*k.units.values(), *k.rules.values(), *k.setups.values()]:
        assert not {r["book"] for r in e["provenance"].get("refs", [])} & unregistered


# ---------------------------------------------------------------- 合成知识库：通过
def test_fixture_passes(kb, tmp_path):
    assert run(kb) == []
    assert run(kb, check_sources=True, books_root=tmp_path / "books") == []


# ---------------------------------------------------------------- 来源与进度
def test_source_hash_mismatch(kb, tmp_path):
    (tmp_path / "books" / "zz.txt").write_bytes(b"changed")
    f = run(kb, check_sources=True, books_root=tmp_path / "books")
    assert cats(f) == {"SOURCE_HASH"}
    assert run(kb) == []                                      # 默认不读原书


def test_source_file_missing(kb, tmp_path):
    (tmp_path / "books" / "zz.txt").unlink()
    assert cats(run(kb, check_sources=True, books_root=tmp_path / "books")) == {"SOURCE_FILE"}


def test_ref_to_unregistered_book(kb):
    edit_jsonl(kb / "KNOWLEDGE_BASE.jsonl",
               lambda items: [{**items[0], "id": "KU-AID-YY-001", "provenance": {"origin": "BOOK", "refs": [{**REF, "book": "YY"}]}}])
    assert "SOURCE_UNREGISTERED" in cats(run(kb))


def test_ref_to_unprocessed_chapter(kb):
    edit_jsonl(kb / "KNOWLEDGE_BASE.jsonl",
               lambda items: [{**items[0], "provenance": {"origin": "BOOK", "refs": [{**REF, "chapter": "2"}]}}])
    assert cats(run(kb)) == {"SOURCE_CHAPTER"}


def test_unregistered_book_chapters_must_be_unprocessed(kb):
    edit_yaml(kb / "PROGRESS.yaml", lambda p: p["books"]["YY"].update(
        chapters=[{"id": "1", "title": "x", "status": "PROCESSED"}]))
    assert cats(run(kb)) == {"PROGRESS"}


def test_unparseable_needs_reason(kb):
    edit_yaml(kb / "PROGRESS.yaml", lambda p: p["books"]["ZZ"]["chapters"].append(
        {"id": "3", "title": "图", "status": "UNPARSEABLE"}))
    assert cats(run(kb)) == {"SCHEMA"}


def test_registered_book_without_chapters(kb):
    edit_yaml(kb / "PROGRESS.yaml", lambda p: p["books"]["ZZ"].update(chapters=[]))
    assert "PROGRESS" in cats(run(kb))


# ---------------------------------------------------------------- 条目 schema 与出处
def test_orig_page_format(kb):
    edit_jsonl(kb / "KNOWLEDGE_BASE.jsonl", lambda items: [
        {**items[0], "provenance": {"origin": "BOOK", "refs": [{**REF, "orig_page": "P165"}]}}])
    assert run(kb) == []
    edit_jsonl(kb / "KNOWLEDGE_BASE.jsonl", lambda items: [
        {**items[0], "provenance": {"origin": "BOOK", "refs": [{**REF, "orig_page": "第165页"}]}}])
    assert cats(run(kb)) == {"SCHEMA"}


def test_repo_books_registered_with_chapters():
    k = load(REAL)
    for b in k.sources["books"]:
        assert b["status"] == "REGISTERED" and len(b["sha256"]) == 64 and b["locator_kind"] == "page"
        chs = k.progress["books"][b["code"]]["chapters"]
        assert chs and all(c["status"] in ("UNPROCESSED", "IN_PROGRESS", "PROCESSED", "UNPARSEABLE") for c in chs)
        nums = [int(c["id"]) for c in chs if c["id"].isdigit()]
        assert nums == list(range(1, len(nums) + 1))                      # 编号章节连续，没有漏章


def test_unit_without_provenance(kb):
    edit_jsonl(kb / "KNOWLEDGE_BASE.jsonl", lambda items: [{**items[0], "provenance": {"origin": "BOOK"}}])
    assert cats(run(kb)) == {"SCHEMA"}


def test_ai_derived_needs_derived_from(kb):
    u = {**UNIT, "id": "KU-AID-AI-001", "provenance": {"origin": "AI_DERIVED"}}
    edit_jsonl(kb / "KNOWLEDGE_BASE.jsonl", lambda items: items + [u])
    assert cats(run(kb)) == {"SCHEMA"}
    u["provenance"]["derived_from"] = ["KU-AID-ZZ-001"]
    edit_jsonl(kb / "KNOWLEDGE_BASE.jsonl", lambda items: items[:1] + [u])
    assert run(kb) == []


def test_quote_too_long(kb):
    edit_jsonl(kb / "KNOWLEDGE_BASE.jsonl", lambda items: [
        {**items[0], "provenance": {"origin": "BOOK", "refs": [{**REF, "quote": "x" * 301}]}}])
    assert cats(run(kb)) == {"SCHEMA"}


def test_unknown_type_and_id_mismatch(kb):
    edit_jsonl(kb / "KNOWLEDGE_BASE.jsonl", lambda items: [{**items[0], "type": "OPINION"}])
    assert cats(run(kb)) == {"SCHEMA"}
    edit_jsonl(kb / "KNOWLEDGE_BASE.jsonl", lambda items: [{**items[0], "type": "PRINCIPLE", "category": "BREAKOUT"}])
    assert cats(run(kb)) == {"ID_MISMATCH"}


def test_duplicate_id(kb):
    edit_jsonl(kb / "KNOWLEDGE_BASE.jsonl", lambda items: items + items)
    assert cats(run(kb)) == {"DUPLICATE_ID"}


def test_dangling_strategy_spec_ref(kb):
    edit_jsonl(kb / "KNOWLEDGE_BASE.jsonl", lambda items: [{**items[0], "strategy_spec_refs": ["strategy-spec#4.99"]}])
    assert cats(run(kb)) == {"DANGLING_REF"}


# ---------------------------------------------------------------- 阈值与表达式
def test_bare_number_threshold(kb):
    edit_yaml(kb / "DECISION_RULES.yaml", lambda d: d["rules"][0]["thresholds"].update(max_daily_loss_r=2))
    assert "SCHEMA" in cats(run(kb))


def test_author_stated_without_source(kb):
    edit_yaml(kb / "DECISION_RULES.yaml",
              lambda d: d["rules"][2]["thresholds"]["min_h"].pop("source"))
    assert cats(run(kb)) == {"SCHEMA"}


def test_numeric_literal_in_condition(kb):
    edit_yaml(kb / "DECISION_RULES.yaml", lambda d: d["rules"][0].update(trigger=["daily_loss_r >= 2"]))
    f = run(kb)
    assert "EXPR" in cats(f) and any("数字字面量" in x.message for x in f)


def test_condition_uses_undeclared_input_or_threshold(kb):
    edit_yaml(kb / "DECISION_RULES.yaml", lambda d: d["rules"][0].update(trigger=["weekly_loss_r >= thr.nope"]))
    msgs = [x.message for x in run(kb) if x.category == "EXPR"]
    assert any("weekly_loss_r" in m for m in msgs) and any("thr.nope" in m for m in msgs)


def test_enter_only_in_setup_or_trigger_layer(kb):
    edit_yaml(kb / "DECISION_RULES.yaml", lambda d: d["rules"][1].update(action="ENTER_LONG"))
    assert "SCHEMA" in cats(run(kb))


@pytest.mark.parametrize("bad", ["__import__('os')", "open('x')", "a.b", "a[0]", "lambda: 1", "x if y else z",
                                 "thr", "a >= 3", "[a, b]"])
def test_expression_rejects_unsafe(bad):
    with pytest.raises(expr.ExprError):
        expr.parse(bad)


def test_expression_eval():
    t = {"lim": 2.5}
    assert expr.evaluate("a >= thr.lim and b in ('X', 'Y')", {"a": 3, "b": "X"}, t) is True
    assert expr.evaluate("not a > 0", {"a": 0}, t) is True
    assert expr.evaluate("(a - b) / thr.lim >= thr.lim", {"a": 10, "b": 3}, t) is True       # 7 / 2.5 = 2.8
    assert expr.parse("a > thr.x and c == 'Q'").features == {"a", "c"}
    with pytest.raises(expr.MissingInput):
        expr.evaluate("a > thr.lim", {}, t)


# ---------------------------------------------------------------- 推理器
def test_risk_layer_vetoes_entry():
    d = infer.decide(RULES[:3], {**BASE, "daily_loss_r": 3})
    assert d.decision == "NO_TRADE" and d.blocked_by == ["R-RISK-001"] and "R-SET-001" in d.fired


def test_missing_input_gives_insufficient():
    d = infer.decide(RULES[:3], {"always_in": "BULL", "h_count": 3, "reversal_confirmed": False})
    assert d.decision == "INSUFFICIENT_INPUT" and d.insufficient == ["R-RISK-001"]
    d = infer.decide(RULES[:3], {**BASE, "daily_loss_r": None})        # null 也算缺失
    assert d.decision == "INSUFFICIENT_INPUT"


def test_both_sides_is_wait_and_flags():
    short = rule("R-SET-003", "SETUP", ["always_in"], ["always_in == 'BULL'"], "ENTER_SHORT")
    assert infer.decide([RULES[2], short], BASE).decision == "WAIT"
    d = infer.decide([RULES[4]], {"in_position": True, "exit_requested": True, "stop_hit": False, "target_hit": False})
    assert d.flags == ["EARLY_EXIT"] and d.decision == "WAIT" and d.management == "NONE"


# ---------------------------------------------------------------- 测试用例与验证状态
def test_failing_test_case(kb):
    edit_jsonl(kb / "TEST_CASES.jsonl", lambda items: [
        {**t, "expected": {"decision": "LONG"}} if t["id"] == "T-R-RISK-001-NORMAL-01" else t for t in items])
    f = run(kb)
    assert cats(f) == {"TEST_FAILED"} and f[0].id == "T-R-RISK-001-NORMAL-01"


def test_missing_test_category(kb):
    edit_jsonl(kb / "TEST_CASES.jsonl", lambda items: [t for t in items if t["id"] != "T-R-RISK-001-MISSING-01"])
    f = run(kb)
    assert cats(f) == {"MISSING_TEST_CATEGORY"} and "MISSING" in f[0].message


def test_test_cases_must_be_synthetic(kb):
    edit_jsonl(kb / "TEST_CASES.jsonl", lambda items: [{**items[0], "data_origin": "DATABENTO"}] + items[1:])
    assert "SCHEMA" in cats(run(kb))


def test_logic_checked_requires_passing_tests(kb):
    edit_yaml(kb / "DECISION_RULES.yaml", lambda d: d["rules"][0]["validation"].update(logic="LOGIC_CHECKED"))
    assert run(kb) == []
    edit_yaml(kb / "DECISION_RULES.yaml", lambda d: d["rules"][3]["validation"].update(logic="LOGIC_CHECKED"))
    assert cats(run(kb)) == {"VALIDATION_STATUS"}                    # R-SET-002 没有自己的测试


def test_effectiveness_needs_evaluation_report(kb):
    edit_yaml(kb / "DECISION_RULES.yaml", lambda d: d["rules"][0]["validation"].update(effectiveness="EVALUATED_PASS"))
    assert "SCHEMA" in cats(run(kb))
    edit_yaml(kb / "DECISION_RULES.yaml",
              lambda d: d["rules"][0]["validation"].update(evidence=["reports/does-not-exist.md"]))
    assert cats(run(kb)) == {"EVIDENCE"}


def test_setup_backtest_results_and_sizing(kb):
    edit_yaml(kb / "SETUPS.yaml", lambda d: d["setups"][0].update(backtest_results={"win_rate": 0.6}))
    assert "SCHEMA" in cats(run(kb))
    edit_yaml(kb / "SETUPS.yaml", lambda d: d["setups"][0].update(
        backtest_results="NOT_RUN", position_sizing={"method": "FIXED_ONE_CONTRACT_RESEARCH", "quantity": 3}))
    assert "SCHEMA" in cats(run(kb))


# ---------------------------------------------------------------- 版本与变更记录
def bump_rule(kb, evidence):
    old = copy.deepcopy(RULES[0])
    edit_yaml(kb / "DECISION_RULES.yaml", lambda d: d["rules"][0].update(version=2, objective="改写后的目标"))
    edit_yaml(kb / "kb.yaml", lambda m: m.update(version="0.2.0"))
    cl = kb / "CHANGELOG.md"
    entry = {"version": "0.2.0", "date": "2026-12-07", "changes": [{"id": "R-RISK-001", "kind": "MODIFIED"}],
             "reason": "测试", "evidence": evidence}
    cl.write_text(cl.read_text(encoding="utf-8") + "\n```yaml\n" + yaml.safe_dump(entry, allow_unicode=True) + "```\n",
                  encoding="utf-8")
    return old


def test_modified_rule_keeps_history(kb):
    before = load(kb).digest
    old = bump_rule(kb, [{"kind": "SOURCE", "ref": "ZZ 1 p10"}])
    f = run(kb)
    assert cats(f) == {"ARCHIVE"}                                      # 旧版本没归档
    write_jsonl(kb / "ARCHIVE.jsonl", [old])
    assert run(kb) == []
    assert load(kb).digest != before


def test_single_case_cannot_justify_modification(kb):
    old = bump_rule(kb, [{"kind": "CASE", "ref": "2024-03-05 一笔亏损"}])
    write_jsonl(kb / "ARCHIVE.jsonl", [old])
    assert cats(run(kb)) == {"SINGLE_CASE"}


def test_version_bump_must_be_logged(kb):
    edit_yaml(kb / "DECISION_RULES.yaml", lambda d: d["rules"][0].update(version=2))
    write_jsonl(kb / "ARCHIVE.jsonl", [RULES[0]])
    assert cats(run(kb)) == {"CHANGELOG"}


def test_changelog_version_matches_meta(kb):
    edit_yaml(kb / "kb.yaml", lambda m: m.update(version="0.9.0"))
    assert cats(run(kb)) == {"CHANGELOG"}


# ---------------------------------------------------------------- 提示词与 Skills
def test_prompt_references_unknown_id(kb):
    (kb / "MASTER_SYSTEM_PROMPT.md").write_text(PROMPT_MD + "\n见 R-RISK-099。\n", encoding="utf-8")
    f = run(kb)
    assert cats(f) == {"DANGLING_REF"} and f[0].id == "R-RISK-099"


def test_prompt_section_missing(kb):
    (kb / "MASTER_SYSTEM_PROMPT.md").write_text(PROMPT_MD.replace("## Feedback Loop", "## 其他"), encoding="utf-8")
    assert cats(run(kb)) == {"PROMPT_SECTION"}


def test_skill_without_output_schema(kb):
    (kb / "SKILLS" / "demo" / "output.schema.json").unlink()
    assert cats(run(kb)) == {"SKILL"}


def test_skill_schema_must_extend_base(kb):
    (kb / "SKILLS" / "demo" / "output.schema.json").write_text(json.dumps({"type": "object",
                                                                           "properties": {"skill": {"const": "demo"}}}))
    assert cats(run(kb)) == {"SKILL"}


def test_skill_doc_references_unknown_id(kb):
    (kb / "SKILLS" / "demo" / "SKILL.md").write_text(SKILL_MD + "\n依赖 S-404\n", encoding="utf-8")
    assert cats(run(kb)) == {"DANGLING_REF"}


# ---------------------------------------------------------------- 摘要
def test_digest_independent_of_line_order(kb):
    before = load(kb).digest
    edit_jsonl(kb / "TEST_CASES.jsonl", lambda items: list(reversed(items)))
    assert load(kb).digest == before
    edit_jsonl(kb / "TEST_CASES.jsonl", lambda items: [{**items[0], "description": "改了"}] + items[1:])
    assert load(kb).digest != before


def test_context_summary_has_no_quotes(kb):
    k = load(kb)
    s = context_summary(k, ["R-RISK-001", "KU-AID-ZZ-001"])
    assert s[0]["conclusion"] == "RISK:FORBID_ALL" and s[1]["effectiveness"] == "UNVALIDATED"
    assert "synthetic test quote" not in json.dumps(s)
    with pytest.raises(KeyError):
        context_summary(k, ["R-RISK-404"])


def test_validation_does_not_touch_databases(kb, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("知识库校验不应打开数据库")
    monkeypatch.setattr(sqlite3, "connect", boom)
    assert run(kb) == []


def test_boundary_test_catches_logic_change(kb):
    edit_yaml(kb / "DECISION_RULES.yaml", lambda d: d["rules"][0].update(trigger=["daily_loss_r > thr.max_daily_loss_r"]))
    f = run(kb)
    assert cats(f) == {"TEST_FAILED"} and {x.id for x in f} == {"T-R-RISK-001-BOUNDARY-01", "T-S-001-CONFLICT-01"}


def test_repo_skill_schemas_resolve_base():
    from jsonschema import Draft202012Validator
    from trading_agent.knowledge.validate import _schemas
    reg, _ = _schemas(str(H.PROJECT / "schemas" / "knowledge"))
    k = load(REAL)
    assert len(k.skills) == 8
    for name, sk in k.skills.items():
        v = Draft202012Validator(sk["schema"], registry=reg)
        base = {"skill": name, "kb_version": k.version, "knowledge_refs": [], "insufficient_inputs": ["always_in"],
                "validation_status": "UNVALIDATED", "observable_evidence": []}
        assert list(v.iter_errors(base)), name                              # 缺本 Skill 自己的必填字段
        errs = [e.message for e in v.iter_errors({**base, "validation_status": "VALIDATED"})]
        assert any("UNVALIDATED" in m for m in errs), name                  # 公共约束经 $ref 生效

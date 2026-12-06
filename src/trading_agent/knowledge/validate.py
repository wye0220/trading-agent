"""知识库的确定性校验。默认只读仓库内文件；check_sources=True 时另读 books_root 下的原书算 sha256。

不打开运行库、不读行情、不读保留集。
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from ..config import PROJECT_ROOT
from .expr import ExprError, parse
from .infer import decide
from .loader import KnowledgeBase, LoadError, load

CAT_CODES = {"MARKET_REGIME": "REG", "MARKET_STRUCTURE": "STR", "ALWAYS_IN": "AID", "TREND_CONTINUATION": "TRC",
             "REVERSAL": "REV", "TRADING_RANGE": "RNG", "BREAKOUT": "BRK", "FAILED_BREAKOUT": "FBO",
             "LIQUIDITY": "LIQ", "ENTRY_TRIGGER": "ENT", "POSITION_MANAGEMENT": "POS", "EXIT_STRATEGY": "EXT",
             "RISK_MANAGEMENT": "RSK", "PSYCHOLOGY": "PSY", "NO_TRADE": "NTC"}
LAYER_CODES = {"RISK": "RISK", "CONTEXT": "CTX", "SETUP": "SET", "TRIGGER": "TRG", "EXECUTION": "EXE"}
REQUIRED_TEST_CATS = ("NORMAL", "BOUNDARY", "COUNTER", "CONFLICT", "MISSING")
ID_RE = re.compile(r"(?<![A-Za-z0-9-])(KU-[A-Z]{3}-[A-Z]{2}-[0-9]{3,4}|R-(?:RISK|CTX|SET|TRG|EXE)-[0-9]{3}"
                   r"|S-[0-9]{3}|MM-[0-9]{3}|C-[0-9]{3})(?![A-Za-z0-9])")
SKILL_SECTIONS = ("Skill Name", "Description", "Activation Conditions", "Required Inputs", "Knowledge Dependencies",
                  "Execution Steps", "Decision Rules", "Constraints", "Output Schema", "Test Cases", "Failure Modes")
PROMPT_SECTIONS = ("Role", "Mission", "Scope", "Required Inputs", "Knowledge Retrieval", "Core Principles",
                   "Decision Framework", "Execution Workflow", "Priority Rules", "Hard Constraints", "Risk Management",
                   "Exception Handling", "Output Format", "Self-Review", "Feedback Loop")
REQUIRED_DOCS = ("MASTER_SYSTEM_PROMPT.md", "EXECUTION_WORKFLOW.md", "SOURCE_INDEX.md")
SKILL_BASE_ID = "trading-agent/knowledge/skill_output.schema.json"
CN_NUM = "一二三四五六七八九十"


@dataclass(frozen=True)
class Finding:
    file: str
    id: str
    category: str
    message: str

    def to_dict(self) -> dict:
        return asdict(self)


@lru_cache(maxsize=4)
def _schemas(schema_dir: str) -> tuple[Registry, dict[str, dict]]:
    docs = {}
    for p in sorted(Path(schema_dir).glob("*.schema.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(d)
        docs[p.name.removesuffix(".schema.json")] = d
    reg = Registry().with_resources((d["$id"], Resource.from_contents(d)) for d in docs.values())
    return reg, docs


def _validator(project_root: Path, name: str, sub: str | None = None) -> Draft202012Validator:
    reg, docs = _schemas(str(project_root / "schemas" / "knowledge"))
    schema = docs[name]
    if sub:
        schema = {"$id": schema["$id"], "$ref": f"#/$defs/{sub}", "$defs": schema["$defs"]}
    return Draft202012Validator(schema, registry=reg)


def _schema_check(findings: list, project_root: Path, name: str, obj: Any, file: str, kid: str, sub: str | None = None):
    for e in sorted(_validator(project_root, name, sub).iter_errors(obj), key=str):
        where = "/".join(str(p) for p in e.absolute_path) or "(根)"
        findings.append(Finding(file, kid, "SCHEMA", f"{where}：{e.message}"))


def _schema_kind(kid: str) -> tuple[str, str] | None:
    if kid.startswith("KU-"):
        return "knowledge_unit", "KNOWLEDGE_BASE.jsonl"
    if kid.startswith("R-"):
        return "decision_rule", "DECISION_RULES.yaml"
    if kid.startswith("S-"):
        return "setup", "SETUPS.yaml"
    return None


def _strategy_sections(project_root: Path) -> set[str]:
    p = project_root / "docs" / "strategy-spec.md"
    if not p.exists():
        return set()
    out = set()
    for line in p.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^###\s+([0-9]+\.[0-9]+)\s", line)
        if m:
            out.add(m.group(1))
        m = re.match(r"^##\s+([一二三四五六七八九十])、", line)
        if m:
            out.add(str(CN_NUM.index(m.group(1)) + 1))
    return out


def validate(root: Path | str, *, project_root: Path | str | None = None, books_root: Path | str | None = None,
             check_sources: bool = False) -> tuple[KnowledgeBase | None, list[Finding]]:
    project_root = Path(project_root or PROJECT_ROOT)
    try:
        kb = load(root)
    except LoadError as e:
        return None, [Finding(str(e).split("：")[0], "", "LOAD", str(e))]
    f: list[Finding] = []
    for fname, kid in kb.duplicates:
        f.append(Finding(fname, kid, "DUPLICATE_ID", f"ID 重复：{kid}"))
    _check_meta(kb, f)
    books = _check_sources(kb, f, project_root)
    _check_entries(kb, f, project_root, books)
    test_results = _check_tests(kb, f, project_root)
    _check_validation(kb, f, project_root, test_results)
    _check_archive(kb, f, project_root)
    _check_changelog(kb, f)
    _check_docs(kb, f, project_root)
    if check_sources:
        _check_source_files(kb, f, books_root)
    return kb, f


# ---------------------------------------------------------------- 元数据、来源、进度
def _check_meta(kb: KnowledgeBase, f: list):
    v = kb.meta.get("version")
    if not isinstance(v, str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", v):
        f.append(Finding("kb.yaml", "", "META", f"version 必须是语义版本：{v!r}"))


def _check_sources(kb: KnowledgeBase, f: list, project_root: Path) -> dict[str, dict]:
    _schema_check(f, project_root, "source", kb.sources, "SOURCES.yaml", "")
    _schema_check(f, project_root, "source", kb.progress, "PROGRESS.yaml", "", sub="progress")
    books: dict[str, dict] = {}
    for b in kb.sources.get("books") or []:
        if not isinstance(b, dict):
            continue
        if b.get("code") in books:
            f.append(Finding("SOURCES.yaml", b.get("code", ""), "DUPLICATE_ID", "书码重复"))
        books[b.get("code")] = b
    prog = (kb.progress.get("books") or {}) if isinstance(kb.progress, dict) else {}
    index_md = kb.docs.get("SOURCE_INDEX.md", "")
    for code, b in books.items():
        if code not in prog:
            f.append(Finding("PROGRESS.yaml", code, "PROGRESS", f"进度台账里没有书 {code}"))
            continue
        chapters = (prog[code] or {}).get("chapters") or []
        ids = [c.get("id") for c in chapters if isinstance(c, dict)]
        for dup in {i for i in ids if ids.count(i) > 1}:
            f.append(Finding("PROGRESS.yaml", f"{code}:{dup}", "DUPLICATE_ID", "章节 ID 重复"))
        if b.get("status") == "REGISTERED" and not chapters:
            f.append(Finding("PROGRESS.yaml", code, "PROGRESS", f"{code} 已登记，但没有列出章节"))
        if b.get("status") != "REGISTERED":
            for c in chapters:
                if isinstance(c, dict) and c.get("status") != "UNPROCESSED":
                    f.append(Finding("PROGRESS.yaml", f"{code}:{c.get('id')}", "PROGRESS",
                                     f"{code} 还没登记原书，章节只能是 UNPROCESSED"))
        if f"`{code}`" not in index_md:
            f.append(Finding("SOURCE_INDEX.md", code, "SOURCE_INDEX", f"SOURCE_INDEX.md 没有列出书 {code}"))
    for code in prog:
        if code not in books:
            f.append(Finding("PROGRESS.yaml", code, "PROGRESS", f"进度台账里的书 {code} 没有登记"))
    return books


def _chapter(kb: KnowledgeBase, book: str, chapter: str) -> dict | None:
    for c in ((kb.progress.get("books") or {}).get(book) or {}).get("chapters") or []:
        if isinstance(c, dict) and c.get("id") == chapter:
            return c
    return None


def _check_ref(kb: KnowledgeBase, f: list, books: dict, ref: dict, file: str, kid: str):
    book = ref.get("book")
    b = books.get(book)
    if b is None or b.get("status") != "REGISTERED":
        f.append(Finding(file, kid, "SOURCE_UNREGISTERED", f"出处指向未登记的书：{book}"))
        return
    loc = (ref.get("locator") or {}).get("kind")
    if loc and b.get("locator_kind") and loc != b["locator_kind"]:
        f.append(Finding(file, kid, "SOURCE_LOCATOR", f"{book} 的页码体系是 {b['locator_kind']}，出处写的是 {loc}"))
    c = _chapter(kb, book, ref.get("chapter"))
    if c is None:
        f.append(Finding(file, kid, "SOURCE_CHAPTER", f"{book} 没有章节 {ref.get('chapter')!r}"))
    elif c.get("status") not in ("IN_PROGRESS", "PROCESSED"):
        f.append(Finding(file, kid, "SOURCE_CHAPTER", f"{book} 第 {ref.get('chapter')} 章状态是 {c.get('status')}，不能作出处"))


# ---------------------------------------------------------------- 条目
def _check_provenance(kb, f, books, e: dict, file: str, kid: str):
    prov = e.get("provenance") or {}
    for ref in prov.get("refs") or []:
        if isinstance(ref, dict):
            _check_ref(kb, f, books, ref, file, kid)
    for d in prov.get("derived_from") or []:
        if d not in kb.all_ids():
            f.append(Finding(file, kid, "DANGLING_REF", f"derived_from 指向不存在的 {d}"))
        elif d == kid:
            f.append(Finding(file, kid, "DANGLING_REF", "derived_from 不能指向自己"))
    for name, t in (e.get("thresholds") or {}).items():
        if isinstance(t, dict) and isinstance(t.get("source"), dict):
            _check_ref(kb, f, books, t["source"], file, f"{kid}:thr.{name}")


def _check_links(kb, f, e: dict, file: str, kid: str, sections: set[str]):
    for key in ("related", "units", "rules", "no_trade_conditions"):
        for r in e.get(key) or []:
            if r not in kb.all_ids():
                f.append(Finding(file, kid, "DANGLING_REF", f"{key} 指向不存在的 {r}"))
    for s in e.get("strategy_spec_refs") or []:
        if s.split("#", 1)[-1] not in sections:
            f.append(Finding(file, kid, "DANGLING_REF", f"docs/strategy-spec.md 没有第 {s.split('#', 1)[-1]} 节"))


def _check_entries(kb: KnowledgeBase, f: list, project_root: Path, books: dict):
    sections = _strategy_sections(project_root)
    for kid, u in kb.units.items():
        _schema_check(f, project_root, "knowledge_unit", u, "KNOWLEDGE_BASE.jsonl", kid)
        m = re.fullmatch(r"KU-([A-Z]{3})-([A-Z]{2})-[0-9]+", kid)
        if m:
            if CAT_CODES.get(u.get("category")) != m.group(1):
                f.append(Finding("KNOWLEDGE_BASE.jsonl", kid, "ID_MISMATCH",
                                 f"分类码 {m.group(1)} 与分类 {u.get('category')} 不符"))
            prov = u.get("provenance") or {}
            want = "AI" if prov.get("origin") == "AI_DERIVED" else ((prov.get("refs") or [{}])[0] or {}).get("book")
            if want and m.group(2) != want:
                f.append(Finding("KNOWLEDGE_BASE.jsonl", kid, "ID_MISMATCH", f"书码 {m.group(2)} 应为 {want}"))
        _check_provenance(kb, f, books, u, "KNOWLEDGE_BASE.jsonl", kid)
        _check_links(kb, f, u, "KNOWLEDGE_BASE.jsonl", kid, sections)

    for kid, r in kb.rules.items():
        file = "DECISION_RULES.yaml"
        _schema_check(f, project_root, "decision_rule", r, file, kid)
        m = re.fullmatch(r"R-([A-Z]+)-[0-9]+", kid)
        if m and LAYER_CODES.get(r.get("layer")) != m.group(1):
            f.append(Finding(file, kid, "ID_MISMATCH", f"层级码 {m.group(1)} 与层级 {r.get('layer')} 不符"))
        thr = set((r.get("thresholds") or {}).keys())
        inputs = set(r.get("required_inputs") or [])
        for e in [*(r.get("preconditions") or []), *(r.get("trigger") or [])]:
            if not isinstance(e, str):
                continue
            try:
                p = parse(e)
            except ExprError as err:
                f.append(Finding(file, kid, "EXPR", str(err)))
                continue
            for name in sorted(p.features - inputs):
                f.append(Finding(file, kid, "EXPR", f"条件用到 {name}，但它不在 required_inputs 里"))
            for name in sorted(p.thresholds - thr):
                f.append(Finding(file, kid, "EXPR", f"条件用到 thr.{name}，但没有定义这个阈值"))
        _check_provenance(kb, f, books, r, file, kid)
        _check_links(kb, f, r, file, kid, sections)

    for kid, s in kb.setups.items():
        file = "SETUPS.yaml"
        _schema_check(f, project_root, "setup", s, file, kid)
        ma = s.get("max_attempts")
        if isinstance(ma, str) and ma.removeprefix("thr.") not in (s.get("thresholds") or {}):
            f.append(Finding(file, kid, "EXPR", f"max_attempts 引用了未定义的阈值 {ma}"))
        br = s.get("backtest_results")
        if isinstance(br, dict) and not (project_root / br.get("report", "")).exists():
            f.append(Finding(file, kid, "EVIDENCE", f"回测报告不存在：{br.get('report')}"))
        _check_provenance(kb, f, books, s, file, kid)
        _check_links(kb, f, s, file, kid, sections)


# ---------------------------------------------------------------- 测试用例
def _check_tests(kb: KnowledgeBase, f: list, project_root: Path) -> dict[str, list[bool]]:
    results: dict[str, list[bool]] = {}
    file = "TEST_CASES.jsonl"
    for tid, t in kb.tests.items():
        before = len(f)
        _schema_check(f, project_root, "test_case", t, file, tid)
        if len(f) > before:
            results.setdefault(t.get("target", ""), []).append(False)
            continue
        target, cat = t["target"], t["category"]
        if not tid.startswith(f"T-{target}-{cat}-"):
            f.append(Finding(file, tid, "ID_MISMATCH", f"测试 ID 应以 T-{target}-{cat}- 开头"))
        if target not in kb.rules and target not in kb.setups:
            f.append(Finding(file, tid, "DANGLING_REF", f"测试目标不存在：{target}"))
            continue
        missing = [r for r in t["scope_rules"] if r not in kb.rules]
        if missing:
            f.append(Finding(file, tid, "DANGLING_REF", f"scope_rules 里有不存在的规则：{missing}"))
            results.setdefault(target, []).append(False)
            continue
        if target in kb.rules and target not in t["scope_rules"]:
            f.append(Finding(file, tid, "TEST_SCOPE", "scope_rules 必须包含被测规则本身"))
        try:
            got = decide([kb.rules[r] for r in t["scope_rules"]], t["features"]).to_dict()
        except (ExprError, KeyError) as e:
            f.append(Finding(file, tid, "TEST_FAILED", f"推理失败：{e}"))
            results.setdefault(target, []).append(False)
            continue
        exp = t["expected"]
        diffs = [f"{k} 期望 {exp[k]!r}，实际 {got[k]!r}" for k in exp
                 if (sorted(exp[k]) if isinstance(exp[k], list) else exp[k])
                 != (sorted(got[k]) if isinstance(got[k], list) else got[k])]
        if diffs:
            f.append(Finding(file, tid, "TEST_FAILED", "；".join(diffs)))
        results.setdefault(target, []).append(not diffs)

    for kid, r in kb.rules.items():
        if r.get("layer") in ("RISK", "CONTEXT"):
            _coverage(kb, f, kid, "DECISION_RULES.yaml")
    for kid in kb.setups:
        _coverage(kb, f, kid, "SETUPS.yaml")
    return results


def _coverage(kb: KnowledgeBase, f: list, kid: str, file: str):
    have = {t.get("category") for t in kb.tests.values() if t.get("target") == kid}
    miss = [c for c in REQUIRED_TEST_CATS if c not in have]
    if miss:
        f.append(Finding(file, kid, "MISSING_TEST_CATEGORY", f"缺少测试类别：{', '.join(miss)}"))


def _check_validation(kb: KnowledgeBase, f: list, project_root: Path, results: dict[str, list[bool]]):
    for kid, e in [*kb.units.items(), *kb.rules.items(), *kb.setups.items()]:
        v = e.get("validation")
        if not isinstance(v, dict):
            continue
        file = _schema_kind(kid)[1]
        for path in v.get("evidence") or []:
            if not (project_root / path).exists():
                f.append(Finding(file, kid, "EVIDENCE", f"评测证据不存在：{path}"))
        res = results.get(kid, [])
        if v.get("logic") == "LOGIC_CHECKED" or v.get("reproducibility") == "DETERMINISTIC":
            if not res or not all(res):
                f.append(Finding(file, kid, "VALIDATION_STATUS", "没有测试用例或有用例未通过，不能标 LOGIC_CHECKED／DETERMINISTIC"))


# ---------------------------------------------------------------- 历史版本与变更记录
def _check_archive(kb: KnowledgeBase, f: list, project_root: Path):
    seen: dict[str, set[int]] = {}
    for a in kb.archive:
        kid, ver = a.get("id"), a.get("version")
        k = _schema_kind(kid or "")
        if k is None:
            f.append(Finding("ARCHIVE.jsonl", str(kid), "ARCHIVE", "归档条目的 ID 无法识别"))
            continue
        _schema_check(f, project_root, k[0], a, "ARCHIVE.jsonl", f"{kid}@v{ver}")
        if ver in seen.setdefault(kid, set()):
            f.append(Finding("ARCHIVE.jsonl", kid, "ARCHIVE", f"版本 {ver} 归档了两次"))
        seen[kid].add(ver)
    for kid, e in [*kb.units.items(), *kb.rules.items(), *kb.setups.items()]:
        ver = e.get("version")
        if not isinstance(ver, int):
            continue
        have = seen.get(kid, set())
        missing = [v for v in range(1, ver) if v not in have]
        if missing:
            f.append(Finding("ARCHIVE.jsonl", kid, "ARCHIVE", f"当前是 v{ver}，缺少旧版本 {missing} 的归档"))
        if any(v >= ver for v in have):
            f.append(Finding("ARCHIVE.jsonl", kid, "ARCHIVE", f"归档里有不低于当前版本 v{ver} 的条目"))
    for kid in set(seen) - kb.all_ids():
        f.append(Finding("ARCHIVE.jsonl", kid, "ARCHIVE", "归档了一个当前不存在的条目（ID 不得删除）"))


def _check_changelog(kb: KnowledgeBase, f: list):
    if not kb.changelog:
        f.append(Finding("CHANGELOG.md", "", "CHANGELOG", "没有任何变更记录"))
        return
    modified: set[str] = set()
    for i, c in enumerate(kb.changelog, 1):
        where = f"#{i}"
        if not isinstance(c, dict) or not all(k in c for k in ("version", "date", "changes", "reason", "evidence")):
            f.append(Finding("CHANGELOG.md", where, "CHANGELOG", "记录缺少 version、date、changes、reason 或 evidence"))
            continue
        ev = c.get("evidence") or []
        kinds = [e.get("kind") for e in ev if isinstance(e, dict)]
        if not ev or any(k not in ("SOURCE", "CASE", "REPORT", "STRUCTURAL") for k in kinds):
            f.append(Finding("CHANGELOG.md", where, "CHANGELOG", "evidence 为空或 kind 不合法"))
        for ch in c.get("changes") or []:
            if not isinstance(ch, dict) or ch.get("kind") not in ("ADDED", "MODIFIED", "DEPRECATED", "STRUCTURAL"):
                f.append(Finding("CHANGELOG.md", where, "CHANGELOG", f"changes 条目不合法：{ch!r}"))
                continue
            if ch["kind"] != "STRUCTURAL" and ch.get("id") not in kb.all_ids():
                f.append(Finding("CHANGELOG.md", where, "DANGLING_REF", f"变更记录指向不存在的 {ch.get('id')}"))
            if ch["kind"] == "MODIFIED":
                modified.add(ch.get("id"))
                if kinds == ["CASE"]:
                    f.append(Finding("CHANGELOG.md", ch.get("id", where), "SINGLE_CASE",
                                     "修改的依据只有一个交易案例"))
    if str(kb.changelog[-1].get("version")) != str(kb.meta.get("version")):
        f.append(Finding("CHANGELOG.md", "", "CHANGELOG",
                         f"最后一条记录的版本 {kb.changelog[-1].get('version')} 与 kb.yaml 的 {kb.meta.get('version')} 不一致"))
    for kid, e in [*kb.units.items(), *kb.rules.items(), *kb.setups.items()]:
        if isinstance(e.get("version"), int) and e["version"] > 1 and kid not in modified:
            f.append(Finding("CHANGELOG.md", kid, "CHANGELOG", f"{kid} 是 v{e['version']}，变更记录里没有它的 MODIFIED"))


# ---------------------------------------------------------------- 提示词、Skills、文档
def _sections(md: str) -> set[str]:
    return {m.strip() for m in re.findall(r"^##\s+(.+?)\s*$", md, re.M)}


def _check_docs(kb: KnowledgeBase, f: list, project_root: Path):
    for name in REQUIRED_DOCS:
        if name not in kb.docs:
            f.append(Finding(name, "", "MISSING_FILE", f"缺少 {name}"))
    texts = {**kb.docs, **{f"SKILLS/{k}/SKILL.md": v["md"] or "" for k, v in kb.skills.items()}}
    ids = kb.all_ids()
    for name, text in texts.items():
        for kid in sorted(set(ID_RE.findall(text)) - ids):
            f.append(Finding(name, kid, "DANGLING_REF", f"文中引用了知识库里没有的 {kid}"))
    prompt = kb.docs.get("MASTER_SYSTEM_PROMPT.md")
    if prompt is not None:
        have = {s.split("：")[0].split(":")[0].strip() for s in _sections(prompt)}
        for s in PROMPT_SECTIONS:
            if s not in have:
                f.append(Finding("MASTER_SYSTEM_PROMPT.md", "", "PROMPT_SECTION", f"缺少一节：{s}"))
    reg, _ = _schemas(str(project_root / "schemas" / "knowledge"))
    for name, sk in kb.skills.items():
        where = f"SKILLS/{name}"
        if sk["md"] is None:
            f.append(Finding(where, name, "SKILL", "缺少 SKILL.md"))
        else:
            have = {s.split("：")[0].split(":")[0].strip() for s in _sections(sk["md"])}
            for s in SKILL_SECTIONS:
                if s not in have:
                    f.append(Finding(where + "/SKILL.md", name, "SKILL", f"缺少一节：{s}"))
        if sk["schema_error"]:
            f.append(Finding(where, name, "SKILL", f"output.schema.json 不是合法 JSON：{sk['schema_error']}"))
        elif sk["schema"] is None:
            f.append(Finding(where, name, "SKILL", "缺少 output.schema.json"))
        else:
            try:
                Draft202012Validator.check_schema(sk["schema"])
            except Exception as e:  # noqa: BLE001
                f.append(Finding(where, name, "SKILL", f"output.schema.json 不是合法的 JSON Schema：{e}"))
                continue
            refs = [x.get("$ref") for x in sk["schema"].get("allOf") or [] if isinstance(x, dict)]
            if SKILL_BASE_ID not in refs:
                f.append(Finding(where, name, "SKILL", f"output.schema.json 必须在 allOf 里引用 {SKILL_BASE_ID}"))
            skill_const = ((sk["schema"].get("properties") or {}).get("skill") or {}).get("const")
            if skill_const != name:
                f.append(Finding(where, name, "SKILL", f"properties.skill 必须是 const {name!r}"))


def _check_source_files(kb: KnowledgeBase, f: list, books_root: Path | str | None):
    if books_root is None:
        f.append(Finding("SOURCES.yaml", "", "SOURCE_FILE", "没有配置 books_root，无法核对原书"))
        return
    base = Path(books_root)
    for b in kb.sources.get("books") or []:
        if not isinstance(b, dict) or b.get("status") != "REGISTERED":
            continue
        p = base / str(b.get("file"))
        if not p.is_file():
            f.append(Finding("SOURCES.yaml", b.get("code", ""), "SOURCE_FILE", f"原书文件不存在：{p}"))
            continue
        h = hashlib.sha256()
        with open(p, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest() != b.get("sha256"):
            f.append(Finding("SOURCES.yaml", b.get("code", ""), "SOURCE_HASH",
                             f"原书 sha256 与登记不一致：{h.hexdigest()[:12]}… ≠ {str(b.get('sha256'))[:12]}…"))

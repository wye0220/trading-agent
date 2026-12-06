"""读取知识库目录，算出与文件内条目顺序无关的内容摘要和 kb_version。只读仓库内文件。"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from ..config import PROJECT_ROOT

DEFAULT_DIR = Path("docs/knowledge/brooks")
DOC_FILES = ("MASTER_SYSTEM_PROMPT.md", "EXECUTION_WORKFLOW.md", "KNOWLEDGE_MAP.md", "MENTAL_MODELS.md",
             "CONFLICT_MATRIX.md", "VALIDATION_REPORT.md", "SOURCE_INDEX.md", "README.md")
_YAML_BLOCK = re.compile(r"^```yaml\s*\n(.*?)^```", re.S | re.M)


class LoadError(ValueError):
    pass


@dataclass
class KnowledgeBase:
    root: Path
    meta: dict
    sources: dict
    progress: dict
    units: dict[str, dict] = field(default_factory=dict)
    rules: dict[str, dict] = field(default_factory=dict)
    setups: dict[str, dict] = field(default_factory=dict)
    tests: dict[str, dict] = field(default_factory=dict)
    archive: list[dict] = field(default_factory=list)
    changelog: list[dict] = field(default_factory=list)
    skills: dict[str, dict] = field(default_factory=dict)
    docs: dict[str, str] = field(default_factory=dict)
    duplicates: list[tuple[str, str]] = field(default_factory=list)
    digest: str = ""

    @property
    def version(self) -> str:
        return f"{self.meta.get('version')}+{self.digest[:12]}"

    def all_ids(self) -> set[str]:
        return set(self.units) | set(self.rules) | set(self.setups) | self.extra_ids()

    def extra_ids(self) -> set[str]:
        """思维模型（MM-）和冲突（C-）只在 Markdown 里以 `### <ID>` 标题定义。"""
        out = set()
        for name in ("MENTAL_MODELS.md", "CONFLICT_MATRIX.md"):
            out |= set(re.findall(r"^#{2,4}\s+((?:MM|C)-[0-9]{3})\b", self.docs.get(name, ""), re.M))
        return out

    def entry(self, kid: str) -> dict | None:
        return self.units.get(kid) or self.rules.get(kid) or self.setups.get(kid)


def _yaml(path: Path) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise LoadError(f"{path.name}：文件不存在") from None
    except yaml.YAMLError as e:
        raise LoadError(f"{path.name}：YAML 解析失败：{e}") from None


def _jsonl(path: Path) -> list[tuple[int, dict]]:
    if not path.exists():
        raise LoadError(f"{path.name}：文件不存在")
    out = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as e:
            raise LoadError(f"{path.name}:{i}：JSON 解析失败：{e.msg}") from None
        if not isinstance(obj, dict):
            raise LoadError(f"{path.name}:{i}：每行必须是一个 JSON 对象")
        out.append((i, obj))
    return out


def _index(kb: KnowledgeBase, fname: str, items: list[dict], target: dict):
    for obj in items:
        kid = obj.get("id")
        if not isinstance(kid, str):
            raise LoadError(f"{fname}：有一条没有 id")
        if kid in target:
            kb.duplicates.append((fname, kid))
        target[kid] = obj


def _canon(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def load(root: Path | str) -> KnowledgeBase:
    root = Path(root)
    if not root.is_dir():
        raise LoadError(f"知识库目录不存在：{root}")
    meta = _yaml(root / "kb.yaml") or {}
    kb = KnowledgeBase(root=root, meta=meta, sources=_yaml(root / "SOURCES.yaml") or {},
                       progress=_yaml(root / "PROGRESS.yaml") or {})
    _index(kb, "KNOWLEDGE_BASE.jsonl", [o for _, o in _jsonl(root / "KNOWLEDGE_BASE.jsonl")], kb.units)
    rules = (_yaml(root / "DECISION_RULES.yaml") or {}).get("rules") or []
    setups = (_yaml(root / "SETUPS.yaml") or {}).get("setups") or []
    if not isinstance(rules, list) or not isinstance(setups, list):
        raise LoadError("DECISION_RULES.yaml 的 rules、SETUPS.yaml 的 setups 必须是列表")
    _index(kb, "DECISION_RULES.yaml", rules, kb.rules)
    _index(kb, "SETUPS.yaml", setups, kb.setups)
    _index(kb, "TEST_CASES.jsonl", [o for _, o in _jsonl(root / "TEST_CASES.jsonl")], kb.tests)
    kb.archive = [o for _, o in _jsonl(root / "ARCHIVE.jsonl")]
    cl = root / "CHANGELOG.md"
    if not cl.exists():
        raise LoadError("CHANGELOG.md：文件不存在")
    for block in _YAML_BLOCK.findall(cl.read_text(encoding="utf-8")):
        try:
            kb.changelog.append(yaml.safe_load(block) or {})
        except yaml.YAMLError as e:
            raise LoadError(f"CHANGELOG.md：yaml 块解析失败：{e}") from None
    for name in DOC_FILES:
        p = root / name
        if p.exists():
            kb.docs[name] = p.read_text(encoding="utf-8").replace("\r\n", "\n")
    sk = root / "SKILLS"
    if sk.is_dir():
        for d in sorted(x for x in sk.iterdir() if x.is_dir()):
            md, sch = d / "SKILL.md", d / "output.schema.json"
            entry = {"md": md.read_text(encoding="utf-8") if md.exists() else None, "schema": None, "schema_error": None}
            if sch.exists():
                try:
                    entry["schema"] = json.loads(sch.read_text(encoding="utf-8"))
                except json.JSONDecodeError as e:
                    entry["schema_error"] = e.msg
            kb.skills[d.name] = entry

    body = {
        "meta": meta, "sources": kb.sources, "progress": kb.progress,
        "units": [kb.units[k] for k in sorted(kb.units)], "rules": [kb.rules[k] for k in sorted(kb.rules)],
        "setups": [kb.setups[k] for k in sorted(kb.setups)], "tests": [kb.tests[k] for k in sorted(kb.tests)],
        "archive": sorted(kb.archive, key=_canon), "changelog": kb.changelog,
        "skills": {k: {"md": v["md"], "schema": v["schema"]} for k, v in sorted(kb.skills.items())},
        "docs": dict(sorted(kb.docs.items())),
    }
    kb.digest = hashlib.sha256(_canon(body).encode()).hexdigest()
    return kb


@lru_cache(maxsize=8)
def _load_cached(path: str) -> KnowledgeBase:
    return load(path)


def load_default(project_root: Path | str | None = None) -> KnowledgeBase:
    """进程内只载入一次（按目录缓存），之后只读使用。"""
    return _load_cached(str(Path(project_root or PROJECT_ROOT) / DEFAULT_DIR))


def context_summary(kb: KnowledgeBase, ids: list[str]) -> list[dict]:
    """给模型的知识摘要：只有 ID、名称、结论性字段和验证状态，不含原书引用。"""
    out = []
    for kid in ids:
        e = kb.entry(kid)
        if e is None:
            raise KeyError(f"知识库里没有 {kid}")
        conclusion = e.get("definition") or e.get("expected_outcome") or e.get("market_context")
        if "action" in e:
            conclusion = f"{e['layer']}:{e['action']}" + (f":{e['flag']}" if e.get("flag") else "")
        val = e.get("validation") or {}
        out.append({"id": kid, "name": e.get("name"), "conclusion": conclusion,
                    "effectiveness": val.get("effectiveness", "UNVALIDATED"), "logic": val.get("logic", "UNCHECKED")})
    return out

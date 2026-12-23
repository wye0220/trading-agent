"""config/evolve_search.yaml 的读取与校验。与 evolve.yaml 分开：那份的摘要参与周度聚合的标识。"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

import yaml

from ..config import ConfigError

LOOPBACK_URL = r"http://(127\.0\.0\.1|localhost|\[::1\])(:\d{1,5})?"
DRAFTERS, SELECTORS = ("ollama",), ("claude",)


@dataclass(frozen=True)
class DrafterConfig:
    provider: str
    model: str
    base_url: str
    max_drafts: int
    drafts_per_call: int
    max_calls: int
    timeout_seconds: int
    max_output_tokens: int
    start_timeout_seconds: int


@dataclass(frozen=True)
class SelectorConfig:
    provider: str
    model: str
    timeout_seconds: int


@dataclass(frozen=True)
class SearchConfig:
    max_trials_per_run: int
    max_minutes: int
    max_trials_per_track: int
    max_forward_checks: int
    blackout_et: tuple[str, str]
    search_alpha: float
    bootstrap_resamples: int
    bootstrap_min_tail: int
    bootstrap_max_resamples: int
    packet_max_tokens: int
    drafter: DrafterConfig
    selector: SelectorConfig
    mechanism_notes: Mapping[str, str]
    key_notes: Mapping[str, Mapping[str, str]]
    inert_keys: Mapping[str, tuple[str, ...]]
    skip_mechanisms: tuple[str, ...]
    version: str

    @property
    def alpha_per_trial(self) -> float:
        """按固定的总尝试上限校正，不随已用次数变化。"""
        return self.search_alpha / self.max_trials_per_track


def _sec(raw: Mapping, name: str) -> Mapping:
    v = raw.get(name)
    if not isinstance(v, Mapping):
        raise ConfigError(f"evolve_search.yaml 缺少 {name} 一节")
    return v


def _int(sec: Mapping, path: str, lo: int = 1) -> int:
    v = sec.get(path.split(".")[-1])
    if isinstance(v, bool) or not isinstance(v, int) or v < lo:
        raise ConfigError(f"evolve_search.yaml：{path} 应为不小于 {lo} 的整数")
    return v


def _text(sec: Mapping, path: str) -> str:
    v = sec.get(path.split(".")[-1])
    if not isinstance(v, str) or not v.strip():
        raise ConfigError(f"evolve_search.yaml：{path} 不能为空")
    return v.strip()


def _notes(raw, path: str) -> dict[str, str]:
    if not isinstance(raw or {}, Mapping):
        raise ConfigError(f"evolve_search.yaml：{path} 应为键值表")
    return {str(k): str(v) for k, v in (raw or {}).items()}


def parse(raw: Mapping) -> SearchConfig:
    b, g, p, d, s = (_sec(raw, k) for k in ("budget", "gate", "packet", "drafter", "selector"))
    bo = b.get("blackout_et")
    if (not isinstance(bo, list) or len(bo) != 2 or not all(isinstance(x, str) and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", x) for x in bo)
            or bo[0] >= bo[1]):
        raise ConfigError("evolve_search.yaml：budget.blackout_et 应为 [\"HH:MM\", \"HH:MM\"]，且先早后晚")
    alpha = g.get("search_alpha")
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)) or not 0 < alpha < 0.5:
        raise ConfigError("evolve_search.yaml：gate.search_alpha 应在 0 到 0.5 之间")
    dp, sp = _text(d, "drafter.provider"), _text(s, "selector.provider")
    if dp not in DRAFTERS:
        raise ConfigError(f"evolve_search.yaml：drafter.provider 只能是 {DRAFTERS}")
    if sp not in SELECTORS:
        raise ConfigError(f"evolve_search.yaml：selector.provider 只能是 {SELECTORS}")
    url = _text(d, "drafter.base_url").rstrip("/")
    if not re.fullmatch(LOOPBACK_URL, url):
        raise ConfigError(f"evolve_search.yaml：drafter.base_url 只能是本机地址：{url}")
    model = _text(d, "drafter.model")
    if "cloud" in model.lower():
        raise ConfigError(f"evolve_search.yaml：drafter.model 不能是云端模型：{model}")
    kn = raw.get("key_notes") or {}
    if not isinstance(kn, Mapping):
        raise ConfigError("evolve_search.yaml：key_notes 应按策略家族分组")
    ik = raw.get("inert_keys") or {}
    if not isinstance(ik, Mapping) or not all(isinstance(v, list) for v in ik.values()):
        raise ConfigError("evolve_search.yaml：inert_keys 应为 家族 → 键列表")
    skip = raw.get("skip_mechanisms") or []
    if not isinstance(skip, list):
        raise ConfigError("evolve_search.yaml：skip_mechanisms 应为列表")
    cfg = SearchConfig(
        max_trials_per_run=_int(b, "budget.max_trials_per_run"), max_minutes=_int(b, "budget.max_minutes"),
        max_trials_per_track=_int(b, "budget.max_trials_per_track"), max_forward_checks=_int(b, "budget.max_forward_checks", 0),
        blackout_et=(bo[0], bo[1]), search_alpha=float(alpha),
        bootstrap_resamples=_int(g, "gate.bootstrap_resamples"), bootstrap_min_tail=_int(g, "gate.bootstrap_min_tail"),
        bootstrap_max_resamples=_int(g, "gate.bootstrap_max_resamples"), packet_max_tokens=_int(p, "packet.max_tokens"),
        drafter=DrafterConfig(dp, model, url, _int(d, "drafter.max_drafts"), _int(d, "drafter.drafts_per_call"),
                              _int(d, "drafter.max_calls"), _int(d, "drafter.timeout_seconds"),
                              _int(d, "drafter.max_output_tokens"), _int(d, "drafter.start_timeout_seconds")),
        selector=SelectorConfig(sp, _text(s, "selector.model"), _int(s, "selector.timeout_seconds")),
        mechanism_notes=_notes(raw.get("mechanism_notes"), "mechanism_notes"),
        key_notes={str(f): _notes(v, f"key_notes.{f}") for f, v in kn.items()},
        inert_keys={str(f): tuple(str(x) for x in v) for f, v in ik.items()}, skip_mechanisms=tuple(str(x) for x in skip),
        version="search-" + hashlib.sha256(json.dumps(raw, sort_keys=True, default=str, ensure_ascii=False).encode()).hexdigest()[:12])
    if cfg.alpha_per_trial * cfg.bootstrap_max_resamples < cfg.bootstrap_min_tail:
        raise ConfigError("evolve_search.yaml：重采样上限不够估计每次尝试的 α（gate.bootstrap_max_resamples）")
    return cfg


def load_search(project_root: Path) -> SearchConfig:
    p = Path(project_root) / "config" / "evolve_search.yaml"
    try:
        return parse(yaml.safe_load(p.read_text(encoding="utf-8")) or {})
    except FileNotFoundError:
        raise ConfigError(f"缺少 {p}") from None

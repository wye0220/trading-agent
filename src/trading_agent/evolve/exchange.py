"""网页版模型的提案：导出起草提示词，导入粘贴回来的 JSON。

导出内容与本机模型看到的相同。导入只写草稿池，不调用模型也不回放；文件内容只当数据，逐条校验。
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from . import packet, search
from .aggregate import EvolveError

SOURCES = ("chatgpt", "gemini")
MAX_BYTES, MAX_ITEMS = 1_000_000, 50


def export(ctx: search.Ctx, path: Path | str, *, n: int = 10, now: int | None = None) -> dict:
    pid, body, refs = search.build_packet(ctx, search.base_trades(ctx))
    if not body["clusters"]:
        raise EvolveError("NO_CLUSTERS", "开发段没有可升级的聚类，没有可导出的内容")
    packet.store(ctx.con, pid, ctx.scope_text, ctx.base_id, ctx.dev_sha, body, refs, int(time.time()) if now is None else now)
    item = search._item_schema(ctx.settings)
    text = (search.draft_prompt(ctx.settings, body, n)
            + f"\n\n输出格式：{{\"packet_id\": \"{pid}\", \"proposals\": [ … ]}}。`packet_id` 原样照抄。每一条的 JSON schema：\n"
            + json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")
    Path(path).write_text(text, encoding="utf-8")
    return {"ok": True, "status": "EXPORTED", "scope": ctx.scope_text, "packet_id": pid, "path": str(path), "chars": len(text)}


def load(ctx: search.Ctx, path: Path | str, source: str, *, now: int | None = None) -> dict:
    if source not in SOURCES:
        raise EvolveError("SOURCE_INVALID", f"--source 只能是 {'、'.join(SOURCES)}")
    now = int(time.time()) if now is None else now
    try:
        if Path(path).stat().st_size > MAX_BYTES:
            raise ValueError("文件超过 1 MB")
        raw = Path(path).read_bytes()
        obj = search.parse_reply(raw.decode("utf-8"))
    except (OSError, ValueError) as e:
        raise EvolveError("PROPOSALS_UNREADABLE", f"提案文件读不了：{e}") from None
    items = obj.get("proposals") if isinstance(obj, dict) else None
    if not isinstance(items, list) or not items or len(items) > MAX_ITEMS:
        raise EvolveError("PROPOSALS_UNREADABLE", f'文件应为 {{"packet_id": "…", "proposals": [1 到 {MAX_ITEMS} 条]}}')
    pid = obj.get("packet_id")
    p = ctx.con.execute("SELECT * FROM search_packets WHERE packet_id=?", (str(pid),)).fetchone()
    if p is None:
        raise EvolveError("PACKET_UNKNOWN", f"没有导出过这个 packet_id：{str(pid)[:60]}")
    if (p["scope"], p["baseline_id"], p["dev_sha256"]) != (ctx.scope_text, ctx.base_id, ctx.dev_sha):
        raise EvolveError("STALE_PACKET", "导出之后基线或开发段内容变了，请重新导出")
    digest = hashlib.sha256(raw).hexdigest()
    if ctx.con.execute("SELECT 1 FROM search_proposals WHERE source=? AND import_sha256=? LIMIT 1", (source, digest)).fetchone():
        return {"ok": True, "status": "ALREADY_IMPORTED", "scope": ctx.scope_text, "valid": 0, "rejected": []}
    refs, tried = json.loads(p["clusters_json"]), search.tried_set(ctx)
    rows = [search.add_proposal(ctx, it, refs=refs, pid=pid, tried=tried, source=source, model_id=f"{source}-web", verified=False,
                                now=now, import_sha=digest) for it in items]
    return {"ok": True, "status": "IMPORTED", "scope": ctx.scope_text, "valid": sum(r["status"] == "VALID" for r in rows),
            "rejected": [{"key": r["key"], "reason": r["reason"]} for r in rows if r["status"] == "REJECTED"]}

"""python -m trading_agent 命令行入口。"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from datetime import date

from . import db, sessions
from .config import DEFAULT_SCOPE, ConfigError, load_settings, parse_scope

# 子命令 -> 负责实现它的阶段。阶段 1 实现 ingest、collect 和最小 scan。
COMMANDS = {
    "ingest": 1, "collect": 1, "scan": 4,
    "plan": 4, "watch": 4, "replay": 5, "baseline": 5, "review": "6A", "evolve": "6B",
    "memory": 7, "evaluate": 8, "shadow": 9, "release": 9, "rollback": 9, "freeze": 9, "monitor": 9,
    "ops": 10, "control": 10, "knowledge": "KB",
}
IMPLEMENTED = {"ingest", "collect", "scan", "plan", "watch", "replay", "baseline", "review", "evolve", "memory", "evaluate",
               "shadow", "release", "rollback", "freeze", "monitor", "ops", "control", "knowledge"}
HELP = {
    "ingest": "扫描数据根目录，增量导入行情并生成数据可得性报告",
    "collect": "只读采集已收线的 K 线并入库。目前唯一的适配器是 Webull，而该账号没有期货行情，所以暂不可用",
    "scan": "数据校验后运行策略和纸面账本，输出 JSON 和中文短报",
    "plan": "人工交易前登记与预检（只给结论，不下单）", "watch": "盘中只读纪律提醒",
    "replay": "在一段日期上回放策略和纸面账本（与 scan 共用同一个引擎）",
    "baseline": "冻结基线：登记数据切分、回放两次校验一致、生成基线报告和功效测算",
    "review": "为已封存的 session 生成日复盘（规则生成，不调用模型）", "evolve": "跨日聚合已复盘的观察，生成候选并维护候选台账和队列（只有 --search 调用模型；不读保留集）", "evaluate": "独立评测：预登记、盲筛、正式确认、回归库、隔离检查（评测真实窗口需要评测身份）",
    "memory": "长期记忆：列出、确认、拒绝、否定、回滚（条目只有结构化字段，不调用模型）",
    "shadow": "正式影子（登记、两臂步进、终点判定）和队列的实时前向预演",
    "release": "发布清单、人工批准（终端里手动确认）和发布状态",
    "rollback": "把一个 scope 回滚到上一已批准的纸面版本（没有上一版本时冻结并停用入场）",
    "freeze": "冻结或解除一个 scope 的新入场（按原因记录和解除）", "monitor": "发布后监控：滚动指标、触发即冻结并告警",
    "ops": "调度动作：盘中节拍、盘后与周度流水、告警分发、模型调用、死信、健康检查（launchd 只调用它）",
    "control": "控制通道：执行一条经身份校验的命令，或拉取 Telegram 消息",
    "knowledge": "蒸馏知识库：确定性校验（只读仓库文件，不打开运行库；--check-sources 时另读原书核对 sha256）",
}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m trading_agent",
                                description="trading-agent：行情只读、纸面模拟。没有任何实盘下单功能。")
    sub = p.add_subparsers(dest="command", metavar="<子命令>")
    for name, phase in COMMANDS.items():
        note = "" if name in IMPLEMENTED else f"（阶段 {phase}，尚未实现）"
        sp = sub.add_parser(name, help=HELP[name] + note)
        sp.add_argument("--scope", default=DEFAULT_SCOPE,
                        help=f"strategy_family:instrument_root:session_type:timeframe，默认 {DEFAULT_SCOPE}")
        sp.add_argument("--json", action="store_true", help="输出 JSON")
        if name == "ingest":
            sp.add_argument("--through", metavar="YYYY-MM-DD",
                            help="开发可见截止日：晚于它的 K 线不进运行库（覆盖 config/paths.yaml 的 dev_visible_through）")
            sp.add_argument("--no-report", action="store_true", help="不生成数据可得性报告")
            sp.add_argument("--trades", metavar="CSV", help="导入人工成交文件（不扫描行情目录）")
            sp.add_argument("--order-events", metavar="CSV", help="导入订单生命周期事件文件（建议与 --trades 一起给）")
            sp.add_argument("--alpaca", action="store_true",
                            help="从 Alpaca 模拟盘读取订单记录和成交并导入（只读；账户取 --account 或默认账户）")
            sp.add_argument("--account", help="--alpaca 时的账户标识")
            sp.add_argument("--rebuild", action="store_true",
                            help="清空派生数据和交易日状态后从原始 K 线重算（改了换月规则等配置后使用）")
        if name == "collect":
            sp.add_argument("--from-mcp", metavar="JSON",
                            help="读 Webull MCP 连接器 get_futures_bars 返回的 JSON 文件（文件里有几个已登记的品种就存几个）")
            sp.add_argument("--fetched-at", metavar="ISO8601", help="该文件的取数时刻（UTC）。缺省用文件的修改时间")
            sp.add_argument("--check-day", metavar="YYYY-MM-DD",
                            help="只检查该交易日 ES、NQ 的已存文件是否覆盖了全部 RTH 5 分钟线（不取数、不写数据）")
            sp.add_argument("--from-tvfeed", action="store_true",
                            help="读 trading-desk price-feed 存在本地的 TradingView 5 分钟线（盘中主来源，只读，来源 tvfeed）")
            sp.add_argument("--from-alpaca", action="store_true",
                            help="取 SPY、QQQ 的 IEX 5 分钟线（Alpaca 行情接口，只读，只取 RTH，来源 alpaca_iex）")
            sp.add_argument("--need-webull", action="store_true",
                            help="此刻要不要取 Webull 备用线：要则退出码 0，不要则 1（盘中脚本用）")
            sp.add_argument("--mcp-request", action="store_true",
                            help="只打印此刻该向 Webull MCP 连接器请求的合约代码和起始时刻（不取数、不写数据）")
        if name == "scan":
            sp.add_argument("--as-of", metavar="ISO8601", help="历史扫描的决策时点（UTC，或带时区）。缺省为盘中扫描")
            sp.add_argument("--allow-real-data", action="store_true",
                            help="历史扫描时允许在真实数据上运行策略（还需要已设置开发可见截止日）")
        if name == "plan":
            sp.add_argument("tokens", nargs="*", metavar="字段",
                            help="快捷语法：根代码 方向 入场 止损 目标 手数 理由…（止损、目标可写 -）")
            sp.add_argument("--account", help="账户标识（缺省取 config/manual.yaml 的 default_account_id）")
            sp.add_argument("--activate", metavar="PLAN_ID", help="激活一份已预检的计划（预留风险预算）")
            sp.add_argument("--cancel", metavar="PLAN_ID", help="取消一份计划")
            sp.add_argument("--list", action="store_true", help="列出计划")
        if name == "watch":
            sp.add_argument("--account", help="账户标识")
            sp.add_argument("--once", action="store_true", help="只评估一次就退出")
            sp.add_argument("--interval", type=int, metavar="秒", help="轮询间隔（缺省取 config/watch.yaml，常用 60 或 300）")
        if name == "replay":
            sp.add_argument("--from", dest="start", metavar="YYYY-MM-DD", help="回放起始交易日")
            sp.add_argument("--to", dest="end", metavar="YYYY-MM-DD", help="回放结束交易日")
            sp.add_argument("--run-id", help="运行标识（缺省自动生成）")
        if name == "evolve":
            sp.add_argument("--last", type=int, metavar="N",
                            help="读最近 N 个已封存并已复盘的 session（缺省取 config/evolve.yaml，0 = 全部）")
            sp.add_argument("--run-id", help="策略轨的运行标识（缺省取该 scope 已冻结基线的主运行）")
            sp.add_argument("--account", help="带上这个账户的人工轨观察")
            sp.add_argument("--import-proposals", metavar="JSON", help="导入提案文件（逐条校验，内容只当数据）")
            sp.add_argument("--estimate", action="store_true",
                            help="为队列里还没有效应估计的候选回放开发段和向前验证段，然后重排（每个约几分钟）")
            sp.add_argument("--pre-eval-shadow", action="store_true", help="对排名前几的候选做前向预演（只查可运行性）")
            sp.add_argument("--ledger", action="store_true", help="只显示队列、台账统计和余下的 α 额度")
            sp.add_argument("--search", action="store_true",
                            help="模型提案搜索：本机模型起草、Claude 筛选、开发段回放、向前验证（每个改动约十分钟）")
            sp.add_argument("--max-trials", type=int, metavar="N", help="配合 --search：这次最多回放几个改动（不能超过配置）")
            sp.add_argument("--dry-run", action="store_true", help="配合 --search：只打印会发给模型的内容，不调用模型也不回放")
            sp.add_argument("--search-export", metavar="FILE", help="把起草提示词导出成文件，供粘贴到 ChatGPT 或 Gemini 网页版")
            sp.add_argument("--search-import", metavar="FILE", help="导入网页版给出的提案（只进草稿池；要配 --source）")
            sp.add_argument("--source", choices=["chatgpt", "gemini"], help="--search-import 的来源")
        if name == "evaluate":
            sp.add_argument("--register", nargs="+", metavar="候选", help="预登记：冻结候选、协议和两段窗口（同一次登记的候选共用窗口）")
            sp.add_argument("--screen", metavar="候选", help="阶段 A：20 日盲筛")
            sp.add_argument("--confirm", metavar="候选", help="阶段 B：独立确认窗上的正式检验（只看一次）")
            sp.add_argument("--labels", nargs=2, metavar=("候选", "JSON"), help="解释／纪律类与 Memory 类：读人工标注文件评测")
            sp.add_argument("--status", action="store_true", help="登记、各阶段状态、窗口占用和余下的 α")
            sp.add_argument("--regression", action="store_true", help="跑事故回归库和合成回归")
            sp.add_argument("--incident-list", action="store_true", help="列出回归库条目和待确认的事故草稿")
            sp.add_argument("--incident-confirm", metavar="INCIDENT_ID", help="确认一份事故草稿并收进回归库（收录时独立重放）")
            sp.add_argument("--incident-check", metavar="INCIDENT_ID",
                            help="只试着独立重放一份草稿，不收录（ALL = 全部待确认的草稿）")
            sp.add_argument("--isolation-check", action="store_true", help="以当前身份尝试读保留集目录，逐条报告是否被挡住")
            sp.add_argument("--digests", action="store_true", help="显示评测器和引擎代码的摘要，以及与受保护清单是否一致")
            sp.add_argument("--accept-digests", action="store_true", help="把当前摘要写进受保护的清单（只有评测身份能做）")
        if name == "memory":
            sp.add_argument("--confirm", metavar="候选标识", help="确认一条 Memory 候选（偏好立即生效；其余等评测）")
            sp.add_argument("--reject", metavar="候选标识", help="拒绝一条 Memory 候选")
            sp.add_argument("--reason", default="NOT_WANTED", help="拒绝原因：NOT_WANTED、WRONG、DUPLICATE、INVALID")
            sp.add_argument("--supersede", metavar="ITEM_ID", help="否定一条生效的条目（标 SUPERSEDED，保留历史）")
            sp.add_argument("--evidence", action="append", default=[], metavar="事件标识", help="否定所依据的证据，可重复")
            sp.add_argument("--rollback", metavar="MEMORY_VERSION", help="把头指针指回一个已有的版本")
            sp.add_argument("--history", action="store_true", help="显示最近的 Memory 事件")
            sp.add_argument("--context", metavar="任务类型", help="显示某类任务会注入的条目（如 SessionReview、watch）")
        if name in ("replay", "baseline", "evolve"):
            sp.add_argument("--allow-real-data", action="store_true",
                            help="允许在真实数据上运行（还需要已设置开发可见截止日，且区间不晚于它）")
        if name == "review":
            sp.add_argument("--day", metavar="YYYY-MM-DD", help="复盘这一个交易日")
            sp.add_argument("--from", dest="start", metavar="YYYY-MM-DD", help="区间起始交易日")
            sp.add_argument("--to", dest="end", metavar="YYYY-MM-DD", help="区间结束交易日")
            sp.add_argument("--run-id", help="运行标识（缺省取该 scope 已冻结基线的主运行）")
            sp.add_argument("--account", help="带上这个账户的人工轨")
            sp.add_argument("--seal", action="store_true", help="复盘前先封存 session")
            sp.add_argument("--manual-only", action="store_true",
                            help="只复盘人工轨（账户取 --account 或默认账户）：不需要策略运行，也不读行情")
        if name == "baseline":
            sp.add_argument("--skip-power", action="store_true", help="只冻结基线和出基线报告，不跑扰动和功效测算")
            sp.add_argument("--jobs", type=int, default=1, metavar="N", help="并行回放扰动的进程数（缺省 1）")
        if name == "shadow":
            sp.add_argument("--register", metavar="候选", help="为通过正式确认的候选登记正式影子（计划在登记时冻结）")
            sp.add_argument("--start-day", metavar="YYYY-MM-DD", help="影子起始交易日（缺省为下一个交易日；必须晚于已有数据）")
            sp.add_argument("--step", action="store_true", help="以此刻为决策时点推进全部影子两臂和队列的实时前向预演")
            sp.add_argument("--finish", metavar="候选", help="到预登记终点后判定影子结果（不到终点会被拒绝）")
            sp.add_argument("--status", action="store_true", help="影子登记、进度和结果")
        if name == "release":
            sp.add_argument("--prepare", metavar="候选", help="为影子通过的候选生成发布清单")
            sp.add_argument("--initial-baseline", nargs="?", const="INITIAL", metavar="BASELINE_ID",
                            help="为没有 active 的 scope 生成首次纸面基线清单（缺省取最新的冻结基线）")
            sp.add_argument("--approve", metavar="候选或BASELINE_ID", help="批准并切换 active（要配 --manifest-hash，并在终端里手动确认）")
            sp.add_argument("--manifest-hash", metavar="SHA256", help="要批准的清单摘要")
            sp.add_argument("--status", action="store_true", help="active 版本、入场权限、冻结原因、待批准清单")
        if name == "rollback":
            sp.add_argument("--reason", default="MANUAL", help="回滚原因（记入审计）")
        if name == "freeze":
            sp.add_argument("--cause", default="MANUAL", help="MANUAL（缺省）、MONITOR、DAILY_LOSS、RELEASE")
            sp.add_argument("--reason", help="原因说明")
            sp.add_argument("--cancel-working", action="store_true", help="同时撤掉未成交的入场单")
            sp.add_argument("--unfreeze", action="store_true", help="按政策解除这个原因的冻结")
            sp.add_argument("--status", action="store_true", help="只显示冻结状态")
        if name == "monitor":
            sp.add_argument("--day", metavar="YYYY-MM-DD", help="按这个交易日收盘计算（缺省为最近一个交易日）")
        if name == "ops":
            sp.add_argument("--tick", action="store_true", help="盘中节拍：有新收线的 5 分钟线才扫描各 scope 并推进影子")
            sp.add_argument("--daily", action="store_true", help="盘后：确认线到齐、封存复盘、账本检查、发布后监控")
            sp.add_argument("--weekly", action="store_true", help="每周最后一个交易日：按 scope 聚合")
            sp.add_argument("--evolve-search", action="store_true", help="夜间：按 scope 运行一次模型提案搜索（交易日禁跑时段内不做事）")
            sp.add_argument("--day", metavar="YYYY-MM-DD", help="--daily／--weekly 的交易日（补跑用）")
            sp.add_argument("--dispatch", action="store_true", help="分发未推送的告警（去重、静默）")
            sp.add_argument("--watch-check", action="store_true", help="交易时段内检查 watch 心跳，停了就记 CRITICAL")
            sp.add_argument("--explain", action="store_true", help="用 claude -p 处理解释请求队列（输出过 schema）")
            sp.add_argument("--dlq", action="store_true", help="列出死信队列")
            sp.add_argument("--dlq-replay", metavar="TASK_ID", help="把死信放回队列（ALL = 全部）")
            sp.add_argument("--health", action="store_true", help="心跳、水位、锁、死信、待发告警和恢复命令")
        if name == "control":
            sp.add_argument("--exec", dest="exec_text", metavar="命令", help="以当前系统用户执行一条控制命令（须在 config/control.yaml 绑定）")
            sp.add_argument("--poll", action="store_true", help="拉取 Telegram 控制通道的新消息并执行（须启用并配置）")
            sp.add_argument("--telegram-bind", action="store_true",
                            help="一次性绑定：在群里发 /bind@机器人名 <码> 的人成为控制通道的绑定用户（等 10 分钟）")
            sp.add_argument("--audit", action="store_true", help="最近的控制命令审计")
        if name == "knowledge":
            sp.add_argument("action", choices=["validate"], help="validate：校验知识库")
            sp.add_argument("--dir", metavar="PATH", help="知识库目录，默认 docs/knowledge/brooks")
            sp.add_argument("--check-sources", action="store_true", help="另核对 books_root 下原书文件的 sha256")
        if name not in IMPLEMENTED:
            sp.add_argument("rest", nargs=argparse.REMAINDER, help=argparse.SUPPRESS)
    return p


def _emit(obj: dict, as_json: bool, text: str | None = None):
    if as_json or text is None:
        print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))
    else:
        print(text)


def _manifest_view(settings) -> dict:
    """只读比对：当前代码摘要与受保护清单是否一致。任何身份都能看，不改清单。
    作者身份不能评测真实窗口，也不能签收；那两件仍由 guard.verify／guard.accept 的身份检查把守。"""
    from .evaluation import guard
    r = guard.digests(settings)
    p = guard.manifest_path(settings)
    try:
        man = json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {**r, "manifest": "MANIFEST_MISSING", "mismatched": []}
    except (OSError, ValueError):
        return {**r, "manifest": "MANIFEST_UNREADABLE", "mismatched": []}
    bad = [k for k in r if man.get(k) != r[k]]
    return {**r, "manifest": "DIGEST_MISMATCH" if bad else "MATCH", "mismatched": bad,
            "accepted_by": man.get("accepted_by"), "accepted_at_utc": man.get("accepted_at_utc")}


def main(argv: list[str] | None = None, *, settings=None, adapter=None, registry=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 2

    if args.command not in IMPLEMENTED:
        # 不加载配置、不打开数据库：未实现的子命令不读写任何业务数据。
        _emit({"status": "NOT_IMPLEMENTED", "command": args.command, "phase": str(COMMANDS[args.command]),
               "message": f"{args.command} 由阶段 {COMMANDS[args.command]} 实现"}, True)
        return 3

    try:
        settings = settings or load_settings()
        scope = parse_scope(args.scope, settings)
    except ConfigError as e:
        _emit({"status": "ERROR", "error": "CONFIG", "message": str(e)}, args.json, f"错误：{e}")
        return 2

    if args.command == "knowledge":
        return _knowledge(args, settings)

    con = db.open_runtime(settings)
    try:
        if args.command == "ingest" and args.alpaca:
            from .manual import alpaca as alpaca_mod
            from .manual.broker import BrokerReadError
            from .manual.config import load_manual, risk_for_account
            manual_cfg = load_manual(settings.project_root)
            account = args.account or manual_cfg.default_account_id
            if not account:
                _emit({"ok": False, "status": "ERROR", "error": "CONFIG", "message": "没有账户标识"}, args.json,
                      "错误：没有账户标识：用 --account 指定，或在 config/manual.yaml 里填 default_account_id")
                return 2
            try:
                out = alpaca_mod.sync(settings, con, adapter or alpaca_mod.adapter_for(settings, account), account,
                                      risk_cfg=risk_for_account(settings.project_root, account), manual_cfg=manual_cfg)
            except BrokerReadError as e:
                _emit({"ok": False, "status": "ERROR", "error": "BROKER_READ", "message": str(e)}, args.json, f"读取失败：{e}")
                return 1
            ev, tr = out["results"]
            _emit({"ok": True, **out}, args.json,
                  f"Alpaca {account}：订单事件导入 {ev['imported']}、跳过 {ev['skipped']}；成交导入 {tr['imported']}、"
                  f"跳过 {tr['skipped']}、隔离 {tr.get('quarantined', 0)}、无法解析 {tr['bad_rows']}"
                  + (f"；忽略未登记的代码 {sorted(out['ignored_symbols'])}" if out["ignored_symbols"] else "") + "。")
            return 0

        if args.command == "ingest" and (args.trades or args.order_events):
            from .engine.config import load_risk
            from .manual import trades as trades_mod
            from .manual.config import load_manual
            out = {"ok": True, "results": []}
            try:
                if args.order_events:                 # 先导入订单事件：成交的退出类型要用到它
                    out["results"].append(trades_mod.import_order_events(settings, con, args.order_events))
                if args.trades:
                    out["results"].append(trades_mod.import_trades(
                        settings, con, args.trades, risk_cfg=load_risk(settings.project_root),
                        manual_cfg=load_manual(settings.project_root)))
            except (trades_mod.ImportError_, OSError) as e:
                _emit({"ok": False, "status": "ERROR", "error": "REJECTED", "message": str(e)}, args.json,
                      f"拒收：{e}")
                return 1
            text = "\n".join(
                f"{'订单事件' if r['kind'] == 'order_events' else '成交'}：导入 {r['imported']}，跳过 {r['skipped']}，"
                + (f"隔离 {r['quarantined']}，" if "quarantined" in r else "") + f"无法解析 {r['bad_rows']}"
                + (f"（{r['first_error']}）" if r.get("first_error") else "") for r in out["results"])
            _emit(out, args.json, text)
            return 0

        if args.command == "ingest":
            from .pipeline import run_ingest
            try:
                through = date.fromisoformat(args.through) if args.through else None
            except ValueError:
                _emit({"status": "ERROR", "error": "CONFIG", "message": f"--through 不是合法日期：{args.through}"},
                      args.json, f"错误：--through 不是合法日期：{args.through}")
                return 2
            db.open_release(settings).close()        # 只建表，不写 active 指针
            s = run_ingest(settings, con, through=through, write_report=not args.no_report, rebuild=args.rebuild)
            text = (f"导入完成（{s['run_id']}，{s['seconds']} 秒）：处理 {s['files_imported']} 个文件，跳过 {s['files_skipped']} 个，"
                    f"不支持 {s['files_unsupported']} 个，拒收 {s['files_rejected']} 个；新增 K 线 {s['bars_inserted']:,}，"
                    f"新 revision {s['revisions_added']:,}，跳过重复 {s['duplicates_skipped']:,}；"
                    f"丢弃价差代码 {s['spread_symbols_dropped']} 个、记录 {s['spread_records_dropped']:,} 条；"
                    f"截止日之后未入库 {s['withheld_after_cutoff']:,} 条"
                    + (f"，从运行库移出 {s['moved_after_cutoff']:,} 条" if s["moved_after_cutoff"] else "")
                    + (f"；放行的实时行情 {s.get('live_after_cutoff', 0):,} 条（只供纸面运行、影子和监控）"
                       if s.get("live_after_cutoff") else "")
                    + ("；实时行情放行冲突：" + "；".join(s["live_window"]["conflicts"])
                       if (s.get("live_window") or {}).get("conflicts") else "") + "。"
                    + (f"\n异常：{s['anomalies']}" if s["anomalies"] else "")
                    + ("\n标记：" + "、".join(s["flags"]) if s["flags"] else "")
                    + (f"\n报告：{s['report']}" if s.get("report") else ""))
            _emit(s, args.json, text)
            return 0

        if args.command == "replay":
            return _replay(args, settings, con, scope, registry)

        if args.command == "baseline":
            return _baseline(args, settings, con, scope, registry)

        if args.command == "review":
            return _review(args, settings, con, scope)

        if args.command == "memory":
            return _memory(args, settings, con, scope)
        if args.command == "evaluate":
            return _evaluate(args, settings, con, scope, registry)
        if args.command in ("shadow", "release", "rollback", "freeze", "monitor"):
            return _release(args, settings, con, scope, registry)
        if args.command == "ops":
            return _ops(args, settings, con, registry)
        if args.command == "control":
            return _control(args, settings, con, registry)
        if args.command == "evolve":
            return _evolve(args, settings, con, scope, registry)

        if args.command == "collect" and args.check_day:
            import csv as _csv

            from . import contracts
            from .collect import csv_path
            try:
                day = date.fromisoformat(args.check_day)
            except ValueError:
                _emit({"ok": False, "error": "CONFIG", "message": f"不是合法日期：{args.check_day}"}, args.json,
                      f"错误：不是合法日期：{args.check_day}")
                return 2
            if not sessions.is_trading_day(day):
                _emit({"ok": True, "trading_day": args.check_day, "is_trading_day": False, "results": []}, args.json,
                      f"{args.check_day} 不是交易日，不需要数据。")
                return 0
            expected = {sessions.iso(s) for s in sessions.expected_rth_slots(day)}
            results = []
            for root in [r for r in settings.collect.get("mcp_roots", ["ES", "NQ"]) if r in settings.instruments]:
                cid = contracts.active_contract(settings.instrument(root), day, settings.roll_rules)
                path = csv_path(settings, root, cid, day.isoformat())
                have, rows = set(), 0
                if path.is_file():
                    with open(path, encoding="utf-8", newline="") as f:
                        for r in _csv.DictReader(f):
                            rows += 1
                            have.add(r["bar_start_utc"])
                missing = len(expected - have)
                results.append({"instrument_root": root, "contract_id": cid, "file": str(path), "rows": rows,
                                "rth_expected": len(expected), "rth_missing": missing, "ok": missing == 0})
            ok = all(r["ok"] for r in results)
            _emit({"ok": ok, "trading_day": args.check_day, "is_trading_day": True, "results": results}, args.json,
                  "\n".join(f"{r['instrument_root']} {r['contract_id']}：{r['rows']} 行，RTH 缺 {r['rth_missing']}/{r['rth_expected']} 根"
                            + ("" if r["ok"] else "  ← 不完整") for r in results))
            return 0 if ok else 1

        if args.command == "collect" and args.need_webull:
            from . import tvfeed
            need, why = tvfeed.needs_fallback(settings, con, scope.instrument_root)
            _emit({"need_webull": need, "reason": why}, args.json, f"{'要' if need else '不要'}取 Webull：{why}")
            return 0 if need else 1
        if args.command == "collect" and args.from_tvfeed:
            from . import tvfeed
            r = tvfeed.collect(settings, con)
            if not r["ok"]:
                _emit(r, args.json, f"本地 TradingView 线没有配置或目录不存在：{r.get('feed_root')}")
                return 1
            text = (f"本地 TradingView 线（tvfeed）：读 {r['files_read']} 个文件，新 {r['new_bars']} 根、修订 {r['revisions']} 根，"
                    f"已有 {r['existing']}；没走完 {r['unclosed']}、放行首日之前 {r['not_live']}、到期周 {r['roll_window']} 根没写。")
            _emit(r, args.json, text)
            return 0
        if args.command == "collect" and args.from_alpaca:
            from . import equity_bars
            r = equity_bars.collect(settings, con)
            if not r["ok"]:
                why = r.get("status") or r.get("error")
                _emit(r, args.json, f"SPY/QQQ 5 分钟线（alpaca_iex）没有取到：{why} {r.get('message') or ''}".strip())
                return 1
            text = (f"SPY/QQQ 5 分钟线（alpaca_iex，{'、'.join(r['symbols'])}，自 {r['from_day']}）：新 {r['new_bars']} 根、"
                    f"修订 {r['revisions']} 根，已有 {r['existing']}；没走完 {r['unclosed']}、RTH 之外 {r['outside']}、"
                    f"放行窗口之外 {r['not_live']} 根没写；价格取整 {r['rounded_prices']} 个。")
            _emit(r, args.json, text)
            return 0
        if args.command == "collect" and args.mcp_request:
            import time as _time

            from . import contracts
            now = int(_time.time())
            day = sessions.trading_day_at(now)
            back = day
            for _ in range(settings.collect["lookback_trading_days"] - 1):
                back = sessions.prev_trading_day(back)
            roots = [r for r in settings.collect.get("mcp_roots", ["ES", "NQ"]) if r in settings.instruments]
            symbols = [contracts.short_symbol(contracts.active_contract(settings.instrument(r), day, settings.roll_rules))
                       for r in roots]
            start = sessions.eth_bounds(back)[0]
            out = {"ok": True, "tool": "get_futures_bars", "symbols": ",".join(symbols), "category": "US_FUTURES",
                   "timespan": "M5", "start_time": sessions.iso(start).replace("Z", ".000Z"),
                   "count": min(1200, (now - start) // 300 + 2), "trading_day": day.isoformat()}
            _emit(out, args.json, f"symbols={out['symbols']} category=US_FUTURES timespan=M5 "
                                  f"start_time={out['start_time']} count={out['count']}（交易日 {out['trading_day']}）")
            return 0

        if args.command == "collect" and args.from_mcp:
            return _collect_mcp(args, settings, con, scope)

        if args.command == "collect":
            from .collect import run_collect
            if adapter is None:
                from .sources.webull import WebullBars
                adapter = WebullBars(project_root=settings.project_root)
            s = run_collect(settings, con, scope, adapter)
            if s["ok"]:
                text = (f"采集完成（{s['run_id']}）：{s['contract_id']} {s['timeframe']}，取到 {s['rows_fetched']} 根，"
                        f"写入 {s['rows_written']} 行（新 {s['new_bars']}，修订 {s['revisions']}），"
                        f"未收线跳过 {s['skipped_unclosed']}，已有跳过 {s['skipped_existing']}。")
            else:
                text = f"采集失败：{s['message']}。没有写入任何数据。"
                if s["error"] == "MARKET_DATA_NOT_SUBSCRIBED":
                    text += "\n说明：Webull 账号没有美国期货行情，实时来源暂缓接入（见 docs/data-contract.md）。"
            _emit(s, args.json, text)
            return 0 if s["ok"] else 1

        if args.command == "scan":
            from . import scanner
            from .strategies.registry import default_registry
            try:
                as_of = sessions.parse_utc(args.as_of) if args.as_of else None
            except ValueError:
                _emit({"status": "ERROR", "error": "CONFIG", "message": f"--as-of 不是合法时刻：{args.as_of}"},
                      args.json, f"错误：--as-of 不是合法时刻：{args.as_of}")
                return 2
            strategy = (registry or default_registry()).get(scope.strategy_family)
            if as_of is None:
                from .release import pointer
                rcon = pointer.open_readonly(settings.release_db)      # 盘中只读发布库
                try:
                    r = scanner.live_scan(settings, con, scope, strategy, release_con=rcon,
                                          registry=registry or default_registry())
                finally:
                    if rcon is not None:
                        rcon.close()
            else:
                r = scanner.historical_scan(settings, con, scope, strategy, as_of,
                                            allow_real_data=args.allow_real_data)
            _emit(r, args.json, r["report"])
            return 0

        if args.command == "plan":
            return _plan(args, settings, con, scope, registry)

        if args.command == "watch":
            return _watch(args, settings, con, scope, registry, adapter)
    finally:
        con.close()
    return 2


def _collect_mcp(args, settings, con, scope) -> int:
    import os
    from datetime import datetime, timezone

    from .collect import run_collect
    from .config import Scope
    from .sources.webull import FetchError
    from .sources.webull_mcp import McpDump
    try:
        now = sessions.parse_utc(args.fetched_at) if args.fetched_at else int(os.path.getmtime(args.from_mcp))
        dump = McpDump(args.from_mcp, datetime.fromtimestamp(now, timezone.utc).date())
    except (FetchError, OSError, ValueError) as e:
        _emit({"ok": False, "status": "ERROR", "error": "BAD_DUMP", "message": str(e)}, args.json, f"拒收：{e}")
        return 1
    results, lines = [], []
    for root, cid in sorted(dump.roots().items()):
        if root not in settings.instruments:
            results.append({"ok": False, "instrument_root": root, "error": "UNREGISTERED_ROOT", "rows_written": 0})
            lines.append(f"{root}：品种没有登记，跳过。")
            continue
        sc = Scope(scope.strategy_family, root, scope.session_type, scope.timeframe)
        s = run_collect(settings, con, sc, dump, now=now)
        results.append({"instrument_root": root, **s})
        lines.append(
            f"{root}：{s['contract_id']} 取到 {s['rows_fetched']} 根，写入 {s['rows_written']} 行"
            f"（新 {s['new_bars']}，修订 {s['revisions']}），未收线跳过 {s['skipped_unclosed']}，"
            f"已有跳过 {s['skipped_existing']}。" if s["ok"] else f"{root}：失败，{s['message']}。没有写入。")
    ok = bool(results) and all(r["ok"] for r in results)
    _emit({"ok": ok, "fetched_at_utc": sessions.iso(now), "results": results}, args.json,
          "\n".join(lines) or "文件里没有任何合约。")
    return 0 if ok else 1


def _release(args, settings, con, scope, registry) -> int:
    """阶段 9 的五个子命令。写发布库的只有 --approve 和 rollback，它们要你在终端里手动确认。"""
    from .engine.config import load_engine, load_risk
    from .release import freeze as rfreeze
    from .release import monitor as rmon
    from .release import pointer
    from .release import run as rrun
    from .release import shadow as rshadow
    from .release.config import load_release
    from .release.guard import ReleaseError, cli_confirm
    cfg = load_release(settings.project_root)
    reg = _registry(registry)
    risk_cfg = load_risk(settings.project_root)
    ro = pointer.open_readonly(settings.release_db)
    try:
        cmd = args.command
        if cmd == "shadow":
            if args.register:
                r = rshadow.register(settings, con, ro, scope, args.register, cfg, registry=reg, risk_cfg=risk_cfg,
                                     start_day=args.start_day)
                p = r["plan"]
                text = (f"已登记影子 {r['shadow_id']}：基线臂 {r['base_release']}，起始日 {p['start_day']}，"
                        f"{p['valid_days']} 个有效日，每臂至少 {p['min_fills_per_arm']} 笔，窗口性质 {p['window_kind']}"
                        + ("（按预期频次凑不够最低成交数，结果多半是 EVIDENCE_INSUFFICIENT）" if p["low_frequency"] else "") + "。")
            elif args.step:
                r = rshadow.step(settings, con, scope, cfg, registry=reg, risk_cfg=risk_cfg,
                                 engine_cfg=load_engine(settings.project_root))
                text = (f"{r['trading_day']} 影子 {len(r['shadows'])} 个、实时前向预演 {len(r['pre_eval_shadow'])} 个已推进"
                        f"（数据 {r['data_status']}）。")
            elif args.finish:
                r = rshadow.finish(settings, con, scope, args.finish, cfg, risk_cfg=risk_cfg)
                text = (f"影子 {r.get('shadow_id')}：{r.get('status')}" + (f"（{'、'.join(r['reasons'])}）" if r.get("reasons") else "")
                        + (f"\n报告：{r['report']}" if r.get("report") else ""))
            else:
                r = rrun.status(con, ro, scope)
                text = "\n".join([f"影子 {len(r['shadows'])} 个："] + [
                    f"  {s['shadow_id']} {s['candidate_id']} 起于 {s['start_day']}，{s['valid_days']} 日，结果 {s['result'] or '进行中'}"
                    for s in r["shadows"]])
                r = {"scope": r["scope"], "shadows": r["shadows"]}
        elif cmd == "release" and (args.prepare or args.initial_baseline):
            target = args.prepare or args.initial_baseline
            r = rrun.prepare(settings, con, ro, scope, target, cfg, registry=reg, risk_cfg=risk_cfg)
            r.pop("manifest")
            text = (f"发布清单 {r['release_id']}（{r['release_type']}）\nmanifest_hash：{r['manifest_hash']}\n"
                    + ("" if r["acceptance_passed"] else "验收没有全部通过：现在不能批准，详见清单。\n")
                    + f"清单：{r['files']['md']}")
        elif cmd == "release" and args.approve:
            if not args.manifest_hash:
                raise ReleaseError("NO_MANIFEST_HASH", "批准要用 --manifest-hash 指定清单摘要")
            approval = cli_confirm(cfg, f"批准 {args.approve} 发布到 {scope}", args.manifest_hash)
            rw = db.open_release(settings)
            try:
                r = rrun.approve(settings, con, rw, scope, args.approve, args.manifest_hash, approval, cfg,
                                 registry=reg, risk_cfg=risk_cfg)
            finally:
                rw.close()
            text = f"{r['status']}：{scope} 的 active 现在是 {r['release_id']}。新版本从下一次扫描起生效。"
        elif cmd == "release":
            r = rrun.status(con, ro, scope)
            a = r["active"]
            text = "\n".join([
                f"{scope}：" + (f"active {a['release_id']}（{a['release_type']}{'，' + '、'.join(a['labels']) if a['labels'] else ''}），"
                               f"入场{'允许' if a['entries_enabled'] else '已停用'}" if a else "没有 active 版本（盘中扫描标 UNRELEASED）"),
                f"冻结：{r['freeze']['paper_frozen_reason'] or '无'}",
                f"待批准的清单 {len(r['pending'])} 份" + "".join(f"\n  {x['release_id']} {x['target']} {x['manifest_hash']}" for x in r["pending"])])
        elif cmd == "rollback":
            if ro is None or pointer.resolve(ro, scope) is None:
                raise ReleaseError("NO_ACTIVE", f"{scope} 没有 active 版本，无从回滚")
            cur = pointer.resolve(ro, scope)
            approval = cli_confirm(cfg, f"回滚 {scope}（当前 {cur['release_id']}）", cur["release_id"])
            rw = db.open_release(settings)
            try:
                r = rrun.rollback(settings, con, rw, scope, approval, cfg, args.reason)
            finally:
                rw.close()
            text = (f"{r['status']}：{r.get('from_release')} → {r.get('to_release') or '无（已冻结并停用入场）'}。"
                    "已有仓位保留原版本，按原止损和截止规则完成。")
        elif cmd == "freeze":
            cause = args.cause.upper()
            if args.unfreeze:
                approval = None
                if cause in cfg.freeze["human_release"]:
                    approval = cli_confirm(cfg, f"解除 {scope} 的 {cause} 冻结", str(scope))
                r = rfreeze.unfreeze(con, scope, cause, args.reason or "MANUAL", cfg, approval=approval)
                text = f"{r['status']}：{scope} {cause}（{r['risk_domain']}）"
            elif args.status:
                r = rfreeze.status(con, scope)
                text = f"{scope}：" + ("、".join(f"{x['cause']}@{x['risk_domain']}" for x in r["causes"]) or "没有冻结") + \
                    (f"；数据阻止 {len(r['data_blocked'])} 个风险域" if r["data_blocked"] else "")
            else:
                import getpass
                r = rfreeze.freeze(con, scope, cause, args.reason, getpass.getuser(), cancel_working=args.cancel_working)
                text = (f"{r['status']}：{scope} 的新入场已停（{cause}，{r['risk_domain']}）"
                        + (f"，撤掉未成交单 {len(r['cancelled_orders'])} 张" if r["cancelled_orders"] else "") + "。")
        else:
            r = rmon.run(settings, con, ro, scope, cfg, risk_cfg=risk_cfg, as_of_day=args.day)
            if r["status"] in ("NO_ACTIVE", "NO_MANIFEST"):
                text = f"{scope}：没有 active 版本，没有可监控的对象。"
            else:
                m = r["metrics"]
                text = (f"{scope} {r['release_id']} 截至 {r.get('as_of_day', '')}：{r['status']}；激活以来 {m['valid_days']} 个有效日、"
                        f"{m['trades']} 笔" + (f"；触发 {'、'.join(b['trigger'] for b in r['breaches'])}，{r['action']}" if r["breaches"] else ""))
        _emit({"status": r.get("status", "OK"), **r} if isinstance(r, dict) else r, args.json, text)
        return 0
    except ReleaseError as e:
        _emit({"status": "REFUSED", "reason": e.reason, "message": str(e)}, args.json, f"拒绝（{e.reason}）：{e}")
        return 1
    finally:
        if ro is not None:
            ro.close()


def _ops(args, settings, con, registry) -> int:
    import time
    from .engine.config import load_engine, load_risk
    from .manual.config import load_manual
    from .ops import alerts as oalerts
    from .ops import daily as odaily
    from .ops import explain as oexplain
    from .ops import health as ohealth
    from .ops import tick as otick
    from .ops.config import load_ops
    from .release.config import load_release
    cfg = load_ops(settings.project_root)
    reg = _registry(registry)
    risk_cfg, engine_cfg = load_risk(settings.project_root), load_engine(settings.project_root)
    notify = oalerts.notifier_for(settings, cfg)
    if args.tick:
        r = otick.run(settings, con, cfg, registry=reg, risk_cfg=risk_cfg, engine_cfg=engine_cfg,
                      release_cfg=load_release(settings.project_root))
        r["dispatch"] = oalerts.dispatch(con, cfg, notify)
        text = f"节拍 {r['status']}：" + "；".join(f"{x['scope']} {x['status']}" + (f"（落后 {x['late_bars']} 根）" if x.get("late_bars") else "")
                                               for x in r.get("scopes", []))
    elif args.daily:
        r = odaily.run_daily(settings, con, cfg, registry=reg, risk_cfg=risk_cfg, engine_cfg=engine_cfg,
                             release_cfg=load_release(settings.project_root), manual_cfg=load_manual(settings.project_root),
                             day=args.day)
        r["dispatch"] = oalerts.dispatch(con, cfg, notify)
        text = f"盘后 {r['status']} {r.get('trading_day')}：" + "；".join(
            f"{x['scope']} {x.get('status')} 复盘 {x.get('review')} 账本 {x.get('ledger')} 监控 {x.get('monitor')}"
            for x in r.get("scopes", [])) + (f"；人工轨 {r['manual_review']}" if r.get("manual_review") else "")
    elif args.weekly:
        r = odaily.run_weekly(settings, con, cfg, registry=reg, manual_cfg=load_manual(settings.project_root), day=args.day)
        r["dispatch"] = oalerts.dispatch(con, cfg, notify)
        text = f"周度 {r['status']} {r.get('trading_day')}"
    elif args.evolve_search:
        from .ops import search as osearch
        r = osearch.run_nightly(settings, con, cfg, registry=reg)
        r["dispatch"] = oalerts.dispatch(con, cfg, notify)
        text = "搜索：" + "；".join(f"{x['scope']} {x['status']}（{x['stop_reason']}），回放 {x['replayed']}，新候选 {len(x['candidates'])}"
                                   for x in r["scopes"])
    elif args.dispatch:
        r = oalerts.dispatch(con, cfg, notify)
        text = f"分发 {r['dispatched']} 条：{r['by_status']}"
    elif args.watch_check:
        acct = cfg.account or load_manual(settings.project_root).default_account_id
        r = oalerts.watch_check(con, settings, acct, int(time.time()))
        r["dispatch"] = oalerts.dispatch(con, cfg, notify)
        text = f"watch 检查：{r['status']}"
    elif args.explain:
        r = oexplain.run(settings, con, cfg, engine_cfg)
        r["dispatch"] = oalerts.dispatch(con, cfg, notify)
        text = f"解释请求：完成 {r['done']}，待重试 {r['retry']}，转入死信 {r['dead']}"
    elif args.dlq:
        rows = oexplain.dlq_list(con)
        r = {"status": "OK", "dead_letters": rows}
        text = "\n".join(f"{x['task_id']} {x['task_type']} {x['status']} 尝试 {x['attempts']}：{x['error']}" for x in rows) or "死信队列是空的。"
    elif args.dlq_replay:
        r = oexplain.dlq_replay(con, args.dlq_replay)
        text = f"放回队列 {len(r['replayed'])} 条。再运行 ops --explain 处理。"
    else:
        r = ohealth.report(con)
        hb = "；".join(f"{k} {v['age_seconds']} 秒前" for k, v in r["heartbeats"].items()) or "没有心跳记录（调度没装）"
        text = (f"心跳：{hb}\n水位：{r['watermarks'] or '无'}\n锁：{[x['name'] for x in r['locks']] or '无'}\n"
                f"死信 {r['dead_letters']}，待解释 {r['pending_explanations']}，待分发告警 {r['undelivered_alerts']}\n"
                "恢复命令见 docs/ops-runbook.md 或 --json 的 recovery。")
    _emit(r, args.json, text)
    return 0


def _control(args, settings, con, registry) -> int:
    from .ops import adapters
    from .ops import control as octl
    from .ops.config import load_control, load_ops
    ccfg, ocfg = load_control(settings.project_root), load_ops(settings.project_root)
    reg = _registry(registry)
    if args.exec_text:
        if not ccfg.cli_enabled:
            _emit({"status": "REFUSED", "reason": "CLI_DISABLED"}, args.json, "本机命令行通道已停用")
            return 1
        r = octl.execute(settings, con, adapters.cli_message(args.exec_text), ccfg, ocfg, registry=reg)
        _emit(r, args.json, f"{r['status']}" + (f"（{r.get('reason')}）" if r.get("reason") else "") +
              (f"：{r.get('text') or r.get('message') or ''}"))
        return 0 if r["status"] in ("DONE", "PENDING_CONFIRM", "DUPLICATE") else 1
    if args.poll or args.telegram_bind:
        token = adapters.telegram_token(settings)
        if not ccfg.telegram_enabled or not token:
            _emit({"status": "NOT_CONFIGURED"}, args.json,
                  "Telegram 控制通道没有启用，或找不到机器人凭证（config/control.yaml、ops/notify-telegram.sh 的凭证位置）")
            return 1
        tr = adapters.telegram_transport(token)
        ccfg = adapters.resolve(settings, ccfg)
        if args.telegram_bind:
            r = adapters.bind(settings, con, ccfg, tr, wait_seconds=600, emit=lambda s: print(s, flush=True))
            _emit(r, args.json, f"{r['status']}" + (f"：已绑定用户（ID 尾号 {r['user_id_suffix']}），共 {r['users']} 个" if r["status"] == "BOUND" else "：没有等到绑定消息"))
            return 0 if r["status"] == "BOUND" else 1
        if not ccfg.telegram_users:
            _emit({"status": "NOT_BOUND"}, args.json, "还没有绑定用户：先运行 control --telegram-bind")
            return 1
        res = []
        for m in adapters.telegram_poll(con, ccfg, tr):
            r = octl.execute(settings, con, m, ccfg, ocfg, registry=reg)
            if m.verified:
                adapters.telegram_reply(ccfg, tr, f"{r['status']} {r.get('reason') or ''} {r.get('text') or r.get('message') or ''}")
            res.append({"message_ref": m.message_ref, "status": r["status"], "reason": r.get("reason")})
        _emit({"status": "OK", "messages": res}, args.json, f"处理 {len(res)} 条消息")
        return 0
    rows = [dict(r) for r in con.execute("SELECT command_id, channel, user_id, command, status, reason, created_at_utc"
                                         " FROM control_commands ORDER BY created_at_utc DESC LIMIT 20")]
    _emit({"status": "OK", "commands": rows}, args.json,
          "\n".join(f"{x['command_id']} {x['channel']}:{x['user_id']} {x['command']} {x['status']} {x['reason'] or ''}" for x in rows)
          or "没有控制命令记录。")
    return 0


def _registry(registry):
    if registry is not None:
        return registry
    from .strategies.registry import default_registry
    return default_registry()


def _knowledge(args, settings) -> int:
    """不打开运行库：知识库校验只读仓库文件（和 --check-sources 时的原书）。"""
    from pathlib import Path

    from . import knowledge
    root = Path(args.dir) if args.dir else settings.project_root / knowledge.DEFAULT_DIR
    kb, findings = knowledge.validate(root, project_root=settings.project_root, books_root=settings.books_root,
                                      check_sources=args.check_sources)
    ok = not findings
    obj = {"ok": ok, "kb_version": kb.version if kb else None, "digest": kb.digest if kb else None,
           "counts": None if kb is None else {"units": len(kb.units), "rules": len(kb.rules), "setups": len(kb.setups),
                                               "tests": len(kb.tests), "skills": len(kb.skills)},
           "findings": [x.to_dict() for x in findings]}
    if ok:
        text = (f"知识库校验通过：{kb.version}（知识单元 {len(kb.units)}、规则 {len(kb.rules)}、Setup {len(kb.setups)}、"
                f"测试 {len(kb.tests)}、Skill {len(kb.skills)}）")
    else:
        text = f"知识库校验失败，{len(findings)} 处：\n" + "\n".join(
            f"  [{x.category}] {x.file} {x.id}：{x.message}" for x in findings)
    _emit(obj, args.json, text)
    return 0 if ok else 1


def _replay(args, settings, con, scope, registry) -> int:
    from .engine import runner
    try:
        if not args.start or not args.end:
            raise ValueError("需要 --from 和 --to")
        start, end = date.fromisoformat(args.start), date.fromisoformat(args.end)
        if end < start:
            raise ValueError("--to 不能早于 --from")
    except ValueError as e:
        _emit({"ok": False, "status": "ERROR", "error": "CONFIG", "message": str(e)}, args.json, f"错误：{e}")
        return 2
    try:
        strategy = _registry(registry).get(scope.strategy_family)
        r = runner.replay(settings, con, scope, strategy, start, end, run_id=args.run_id,
                          allow_real_data=args.allow_real_data)
    except runner.ReplayRefused as e:
        _emit({"ok": False, "status": "REFUSED", "error": "REAL_DATA_BOUNDARY", "message": str(e)}, args.json, f"拒绝：{e}")
        return 1
    except (sqlite3.IntegrityError, runner.ClockError) as e:
        _emit({"ok": False, "status": "ERROR", "error": "RUN", "message": str(e)}, args.json, f"错误：{e}")
        return 1
    tag = " [FIXTURE]" if r["run_mode"] == "fixture" else ""
    _emit({"ok": True, **r}, args.json,
          f"回放完成{tag}（{r['run_id']}）：{r['days']} 个交易日，{r['steps']:,} 步，机会 {r['setups']}，"
          f"订单 {r['orders']}，交易 {r['trades']}，合计 {r['pnl_ticks']} tick。\n这是纸面模拟，不是投资建议。")
    return 0


def _review(args, settings, con, scope) -> int:
    from collections import Counter

    from .review import build as build_mod
    from .review.seal import SealError
    try:
        if args.day and (args.start or args.end):
            raise ValueError("--day 和 --from／--to 不能同时给")
        if args.day:
            start = end = date.fromisoformat(args.day)
        elif args.start and args.end:
            start, end = date.fromisoformat(args.start), date.fromisoformat(args.end)
        else:
            raise ValueError("需要 --day，或 --from 加 --to")
        if end < start:
            raise ValueError("--to 不能早于 --from")
        run_id = args.run_id
        if args.manual_only:
            from .manual.config import load_manual
            run_id, scope = None, None
            args.account = args.account or load_manual(settings.project_root).default_account_id
            if not args.account:
                raise ValueError("只复盘人工轨时需要账户：用 --account 指定，或在 config/manual.yaml 里填 default_account_id")
        elif not run_id:
            r = con.execute("SELECT run_id FROM baselines WHERE scope=? AND status='FROZEN' AND run_id IS NOT NULL"
                            " ORDER BY updated_at_utc DESC LIMIT 1", (str(scope),)).fetchone()
            if r is None:
                raise ValueError(f"没有给 --run-id，{scope} 也没有已冻结的基线")
            run_id = r[0]
    except ValueError as e:
        _emit({"ok": False, "status": "ERROR", "error": "CONFIG", "message": str(e)}, args.json, f"错误：{e}")
        return 2
    results, skipped = [], Counter()
    for d in sessions.trading_days(start, end):
        try:
            results.append(build_mod.run(settings, con, scope, run_id, d.isoformat(), account_id=args.account,
                                         seal_first=args.seal))
        except (SealError, build_mod.ReviewError) as e:
            skipped[e.code] += 1
            if start == end:
                _emit({"ok": False, "status": "REFUSED", "error": e.code, "message": str(e)}, args.json, f"拒绝：{e}")
                return 1
    attr, obs = Counter(), Counter()
    for r in results:
        attr.update(r["attribution"])
        obs.update(r["observations"])
    out = {"ok": bool(results), "run_id": run_id, "scope": str(scope) if scope else f"manual:{args.account}",
           "reviewed": len(results),
           "skipped": dict(skipped), "trades": sum(r["trades"] for r in results),
           "incidents": sum(r["incidents"] for r in results), "candidates": sum(r["candidates"] for r in results),
           "attribution": dict(attr), "observations": dict(obs),
           "results": results if len(results) <= 5 else results[:2] + results[-2:]}
    if len(results) == 1:
        r = results[0]
        text = (f"复盘 {r['session_id']}：交易 {r['trades']} 笔，净 {r['net_usd']} 美元；机会允许 {r['allowed']}、拦截 {r['blocked']}；"
                f"观察 {len(r['observations'])} 条，事故草稿 {r['incidents']} 份。\n报告：{r['reports']['markdown']}")
    else:
        text = (f"复盘 {len(results)} 个 session（{'运行 ' + run_id if run_id else '人工轨，账户 ' + args.account}）"
                + (f"，跳过 {dict(skipped)}" if skipped else "") + f"：交易 {out['trades']} 笔，事故草稿 {out['incidents']} 份。\n"
                + "归因：" + "、".join(f"{k} {v}" for k, v in sorted(attr.items())) + "\n"
                + "观察（按天数）：" + "、".join(f"{k} {v}" for k, v in obs.most_common()) + "\n"
                + "报告目录：" + str(settings.project_root / "reports" / "sessions"))
    _emit(out, args.json, text + "\n这是纸面模拟和执行记录的复盘，不是投资建议。")
    return 0 if results else 1


def _evaluate(args, settings, con, scope, registry) -> int:
    from .evaluation import guard
    from .evaluation import run as ev
    from .evaluation.config import load_eval
    from .evolve.aggregate import EvolveError
    from .incidents import library
    from .research.config import load_research
    try:
        cfg = load_eval(settings.project_root)
        reg = _registry(registry)
        if args.register:
            r = ev.register(settings, con, scope, args.register, cfg=cfg)
            text = (f"已登记 {len(r['registrations'])} 个候选，协议 {r['protocol_id']}。\n"
                    f"盲筛窗：胶囊 {r['screen_window']['capsules']}（{r['screen_window']['start_day']} 至 {r['screen_window']['end_day']}）；"
                    f"确认窗：胶囊 {r['confirm_window']['capsules']}（{r['confirm_window']['start_day']} 至 {r['confirm_window']['end_day']}）。\n"
                    + "\n".join(f"  {x['candidate_id']}（{x['eval_track']}）功效资格 {x['power_eligibility']}" for x in r["registrations"]))
        elif args.screen or args.confirm:
            fn, cid = (ev.screen, args.screen) if args.screen else (ev.confirm, args.confirm)
            r = fn(settings, con, scope, reg, cid, cfg=cfg)
            text = (f"{r['stage']} {cid}：{r['status']}" + (f"（{'、'.join(r['reasons'])}）" if r.get("reasons") else "")
                    + f"\n摘要：{r['summary_report']}\n完整报告在评测方目录。")
        elif args.labels:
            r = ev.labels(settings, con, args.labels[0], args.labels[1], cfg=cfg, registry=reg)
            text = f"标注类评测 {args.labels[0]}：{r['status']}" + (f"（未过：{'、'.join(r['reasons'])}）" if r["reasons"] else "")
        elif args.regression:
            r = ev.regression(settings, con, cfg, registry=reg)
            text = (f"回归{'通过' if r['ok'] else '失败'}。事故库：{r['incidents']['summary']}。合成回归：{r['synthetic']['summary']}")
            _emit({**r, "status": "OK" if r["ok"] else "FAIL"}, args.json, text)
            return 0 if r["ok"] else 1
        elif args.incident_list:
            r = library.listing(con)
            text = (f"回归库 {len(r['library'])} 个条目，待确认的草稿 {len(r['drafts'])} 份。\n"
                    + "\n".join(f"  {x['incident_id']} {x['trading_day']} {x['kind']} {x['status']}" for x in r["library"])
                    + ("\n草稿：\n" + "\n".join(f"  {x['incident_id']} {x['trading_day']} {x['kind']}" for x in r["drafts"]) if r["drafts"] else ""))
        elif args.incident_check:
            ids = ([x["incident_id"] for x in library.listing(con)["drafts"]] if args.incident_check == "ALL"
                   else [args.incident_check])
            res = [library.confirm(settings, con, i, registry=reg, dry_run=True) for i in ids]
            r = {"checked": res, "reproducible": sum(x["would_be"] == "CONFIRMED" for x in res)}
            text = (f"试重放 {len(res)} 份草稿，能独立重放 {r['reproducible']} 份（没有收录，状态没变）。\n"
                    + "\n".join(f"  {x['incident_id']} {x['trading_day']} {x['kind']}：{x['would_be']}"
                                + (f"（{x['replay']['reason']}）" if x['replay']['reason'] else "") for x in res))
        elif args.incident_confirm:
            r = library.confirm(settings, con, args.incident_confirm, registry=reg)
            text = (f"事故 {r['incident_id']}（{r['trading_day']}，{r['kind']}）已收录，状态 {r['status']}"
                    + ("。" if r["status"] == "CONFIRMED" else f"：独立重放对不上（{r['replay']['reason']}），不算覆盖。"))
        elif args.isolation_check:
            r = guard.isolation_check(settings, cfg)
            text = (f"隔离检查（系统用户 {r['user']}）：{r['result']}\n"
                    + "\n".join(f"  {k}：{'读得到' if v == 'READABLE' else '被挡住'}" for k, v in r["paths"].items())
                    + f"\n  封存行情在保留集目录内：{'是' if r['sealed_data_inside_holdout'] else '否'}"
                    + (f"\n问题：{'、'.join(r['problems'])}" if r["problems"] else "") + f"\n{r['note']}")
            _emit(r, args.json, text)
            return 0 if r["result"] == "PASS" else 1
        elif args.digests or args.accept_digests:
            if args.accept_digests:
                guard.accept(settings, cfg)
            r = _manifest_view(settings)
            text = (f"评测器摘要 {r['evaluator_sha256'][:16]}…　引擎摘要 {r['engine_sha256'][:16]}…　"
                    f"发布服务摘要 {r['release_sha256'][:16]}…　清单：{r['manifest']}"
                    + (f"（不符：{'、'.join(r['mismatched'])}）" if r["mismatched"] else "")
                    + (f"，{r['accepted_by']} 签收" if r.get("accepted_by") else ""))
        else:
            r = ev.status(con, scope, load_research(settings.project_root))
            c = r["capsules"]
            text = (f"{r['scope']}：登记 {len(r['registrations'])} 个；胶囊 {c['total']} 个（空闲 {c['FREE']}、已分配 {c['ASSIGNED']}、已解封 {c['UNSEALED']}）\n"
                    + "\n".join(f"  {x['candidate_id']}（{x['eval_track']}）盲筛 {x['screen'] or '未运行'}，确认 {x['confirm'] or '未运行'}"
                                for x in r["registrations"])
                    + "\n" + "\n".join(f"  {fam}：还可登记 {a['formal_tests_left']} 次正式检验，余下 α {a['alpha_remaining']:g}"
                                        for fam, a in r["alpha"].items()))
    except (ev.EvalError, guard.GuardError, library.IncidentError) as e:
        _emit({"ok": False, "status": "REFUSED", "error": e.reason, "message": str(e)}, args.json, f"拒绝（{e.reason}）：{e}")
        return 1
    except EvolveError as e:
        _emit({"ok": False, "status": "REFUSED", "error": e.code, "message": str(e)}, args.json, f"拒绝（{e.code}）：{e}")
        return 1
    except ConfigError as e:
        _emit({"ok": False, "status": "ERROR", "error": "CONFIG", "message": str(e)}, args.json, f"错误：{e}")
        return 2
    _emit({"ok": True, **r}, args.json, text.rstrip() + "\n这是纸面模拟的评测，不是投资建议。")
    return 0


def _memory(args, settings, con, scope) -> int:
    from .memory import context as mctx
    from .memory import items as mitems
    from .memory import store
    from .memory.registry import load_registry

    acts = [a for a in ("confirm", "reject", "supersede", "rollback") if getattr(args, a)]
    try:
        reg = load_registry(settings.project_root)
        if len(acts) > 1:
            raise ValueError("--confirm、--reject、--supersede、--rollback 一次只能给一个")
        if args.confirm:
            r = store.confirm(settings, con, args.confirm, reg=reg)
            text = (f"已确认，生效：{r['sentence']}\nmemory_version：{r['memory_version']}" if r["item_id"] else
                    f"已确认，等待评测（阶段 8）后才生效：{r['sentence']}")
        elif args.reject:
            r = store.reject(con, args.reject, reason=args.reason)
            text = f"已拒绝候选 {args.reject}。"
        elif args.supersede:
            r = store.supersede(settings, con, args.supersede, evidence=args.evidence)
            text = f"条目 {r['item_id']} 已标为 SUPERSEDED。memory_version：{r['memory_version']}"
        elif args.rollback:
            r = store.rollback(con, args.rollback)
            text = f"已回滚到 {r['memory_version']}（{r['items']} 条），之前是 {r['previous_memory_version']}。"
        elif args.history:
            r = {"events": store.history(con)}
            text = "\n".join(f"{e['at']} {e['event']} {e['item_id'] or e['memory_candidate_id'] or ''}"
                             f" {e['from'] or '—'} → {e['to'] or '—'}（{e['actor']}）" for e in r["events"]) or "还没有 Memory 事件。"
        elif args.context:
            r = mctx.build(settings, con, scope, args.context, reg=reg)
            text = (f"{args.context} 会注入 {len(r['items'])} 条（memory_version {r['memory_version'] or '无'}）：\n"
                    + "\n".join("  " + i["sentence"] for i in r["items"]))
        else:
            store.sweep(con)
            loaded = mctx.load(settings, con, scope, reg=reg)
            pend = []
            for c in store.candidates(con):
                try:
                    c["sentence"], c["invalid"] = mitems.sentence(settings, reg, mitems.validate(settings, reg, c["body"])), None
                except mitems.Invalid as e:
                    c["sentence"], c["invalid"] = None, e.reason
                pend.append(c)
            r = {**loaded, "candidates": pend}
            text = (f"memory_version：{loaded['memory_version'] or '无'}，scope {loaded['scope']} 下生效 {len(loaded['items'])} 条"
                    + (f"，排除 {loaded['excluded']}" if loaded["excluded"] else "") + "\n"
                    + "\n".join("  " + i["sentence"] for i in loaded["items"])
                    + (f"\n待处理的候选 {len(pend)} 条：\n" if pend else "\n没有待处理的候选。")
                    + "\n".join(f"  {c['memory_candidate_id']}（{c['status']}）"
                                + (c["sentence"] if c["sentence"] else f"不合法：{c['invalid']}") for c in pend))
    except (store.MemoryError_, db.StaleVersion) as e:
        code = getattr(e, "reason", "STALE_VERSION")
        _emit({"ok": False, "status": "REFUSED", "error": code, "message": str(e)}, args.json, f"拒绝（{code}）：{e}")
        return 1
    except (ValueError, KeyError, ConfigError) as e:
        _emit({"ok": False, "status": "ERROR", "error": "CONFIG", "message": str(e)}, args.json, f"错误：{e}")
        return 2
    _emit({"ok": True, **r}, args.json, text.rstrip())
    return 0


def _evolve(args, settings, con, scope, registry) -> int:
    from .engine import runner
    from .engine.config import load_engine, load_risk
    from .evolve import candidates as cands
    from .evolve import queue
    from .evolve import run as ev
    from .evolve.aggregate import EvolveError
    from .evolve.config import load_evolve
    from .research import splits
    from .research.config import load_research
    log = (lambda m: None) if args.json else (lambda m: print(m, file=sys.stderr, flush=True))
    reg = _registry(registry)
    tail = "\n候选只是待评测的假设，不经独立评测和人工批准不会生效。这不是投资建议。"
    try:
        if sum(map(bool, (args.estimate, args.pre_eval_shadow, args.ledger, args.search, args.search_export, args.search_import))) > 1:
            raise ConfigError("--estimate、--pre-eval-shadow、--ledger、--search、--search-export、--search-import 一次只能用一个")
        if (args.dry_run or args.max_trials is not None) and not args.search:
            raise ConfigError("--dry-run 和 --max-trials 要配合 --search")
        if args.max_trials is not None and args.max_trials < 1:
            raise ConfigError("--max-trials 应为正整数")
        if bool(args.search_import) != bool(args.source):
            raise ConfigError("--search-import 和 --source 要一起用")
        if args.search or args.search_export or args.search_import:
            r, text = _evolve_search(args, settings, con, scope, reg, log)
            _emit(r, args.json, text + tail)
            return 0
        cfg, rcfg = load_evolve(settings.project_root), load_research(settings.project_root)
        if args.estimate:
            r = ev.estimate_queue(settings, con, scope, reg, cfg=cfg, research_cfg=rcfg,
                                  allow_real_data=args.allow_real_data, log=log)
            text = (f"估计了 {len(r['estimated'])} 个候选。\n" + _queue_text(r["queue"]))
        elif args.pre_eval_shadow or args.ledger:
            base = ev.frozen_baseline(con, str(scope))
            queue.supersede(con, str(scope), queue.base_release_of(base["baseline_id"]), cfg)
            ranked = queue.rank(con, str(scope), cfg, rcfg.power)
            if args.ledger:
                from .evolve import search
                from .evolve.search_config import load_search
                sst = search.stats(con, str(scope), base, load_search(settings.project_root))
                r = {"ok": True, "scope": str(scope), "baseline_id": base["baseline_id"], "queue": ranked, "search": sst,
                     "alpha": cands.alpha_summary(con, str(scope), rcfg.power),
                     "candidates": dict(con.execute("SELECT status, COUNT(*) FROM candidates WHERE scope=? GROUP BY 1",
                                                    (str(scope),)).fetchall())}
                text = ("候选：" + ("、".join(f"{k} {v}" for k, v in sorted(r["candidates"].items())) or "无") + "\n"
                        + _queue_text(ranked) + "\n" + "\n".join(
                            f"{fam}：开发尝试 {a['dev_attempts']}，正式检验已登记 {a['formal_registered']}、"
                            f"还可登记 {a['formal_tests_left']}，余下 α {a['alpha_remaining']:g}；搜索尝试 {sst['trials_used'][fam]}"
                            f"（余 {sst['trials_left'][fam]}）" for fam, a in r["alpha"].items())
                        + f"\n向前验证段已看 {sst['forward_views']} 次（余 {sst['forward_left']}）"
                        + "".join(f"\n  {f['source']} {f['model_id']}：提案 {f['proposed']}、合格 {f['valid']}、入选 {f['selected']}、"
                                  f"过开发段 {f['dev_passed']}、过向前验证 {f['forward_passed']}、候选 {f['candidates']}"
                                  for f in sst["funnel"]))
            else:
                r = {"ok": True, "scope": str(scope), **queue.pre_eval_shadow(
                    settings, con, scope, reg, base, ranked, cfg=cfg, risk_cfg=load_risk(settings.project_root),
                    engine_cfg=load_engine(settings.project_root), allow_real_data=args.allow_real_data)}
                text = (f"前向预演：{r['status']}。{r['note']}" if r["status"] != "DONE" else
                        f"前向预演：{len(r['days'])} 个交易日，" + "；".join(
                            f"{x['candidate_id']} {'通过' if x['ok'] else '已看过' if x['ok'] is None else '未通过'}"
                            for x in r["results"]) + f"。{r['note']}")
        else:
            props = ev.load_proposals(args.import_proposals) if args.import_proposals else None
            r = ev.run(settings, con, scope, reg, run_id=args.run_id, account_id=args.account, last_n=args.last,
                       cfg=cfg, research_cfg=rcfg, proposals=props)
            w = r["windows"][0]
            text = (f"聚合 {r['scope']}：{w['sessions']} 个 session（{w['first_day']} 至 {w['last_day']}），"
                    f"聚类 {len(r['clusters'])} 个，可升级 {r['promotable']} 个。\n"
                    f"结果 {r['result']}：新候选 {r['created']} 个，拒绝 {len(r['rejected'])} 个，"
                    f"转 SUPERSEDED {len(r['superseded'])} 个。\n"
                    + "".join(f"  {c['candidate_id']} {c['eval_track']} {c['key']}：{c['from']} → {c['to']}"
                              f"（{c['evidence_days']} 天，{c['action']}）\n" for c in r["candidates"])
                    + "".join(f"  拒绝 {x['source']}：{x['reason']}\n" for x in r["rejected"])
                    + _queue_text(r["queue"]) + f"\n周报：{r['reports']['markdown']}")
    except ConfigError as e:
        _emit({"ok": False, "status": "ERROR", "error": "CONFIG", "message": str(e)}, args.json, f"错误：{e}")
        return 2
    except EvolveError as e:
        _emit({"ok": False, "status": "REFUSED", "error": e.code, "message": str(e)}, args.json, f"拒绝：{e}")
        return 1
    except (runner.ReplayRefused, splits.SplitError) as e:
        _emit({"ok": False, "status": "REFUSED", "error": type(e).__name__, "message": str(e)}, args.json, f"拒绝：{e}")
        return 1
    _emit(r, args.json, text + tail)
    return 0


def _evolve_search(args, settings, con, scope, reg, log) -> tuple[dict, str]:
    from .evolve import exchange, search
    from .ops import search as osearch
    if args.search and not args.dry_run:
        r = osearch.run_one(settings, con, scope, reg, allow_real_data=args.allow_real_data, max_trials=args.max_trials, log=log)
        if r["stop_reason"] in ("BLACKOUT", "LOCKED") and "search_id" not in r:
            return r, ("交易日的禁跑时段内不搜索。" if r["status"] == "BLACKOUT" else "另一个搜索正在运行。")
        return r, (f"搜索 {r['scope']}：{r['status']}（{r['stop_reason']}），回放 {r['replayed']} 个改动，"
                   f"新候选 {len(r['candidates'])} 个。\n"
                   + "".join(f"  {t['key']} → {t['to']}（{t['track']}）：{t['status']}\n" for t in r["trials"])
                   + "".join(f"  警告 {w['kind']}：{w['message']}\n" for w in r["warnings"]) + f"报告：{r['reports']['markdown']}")
    ctx = search.context(settings, con, scope, reg, allow_real_data=args.allow_real_data, **osearch.configs(settings))
    if args.search_export:
        r = exchange.export(ctx, args.search_export)
        return r, (f"已导出 {r['path']}（{r['chars']} 字）。粘贴到网页版之前，先关闭账号里把内容用于训练的选项；"
                   "把回复存成文件，再用 --search-import 导入。")
    if args.search_import:
        r = exchange.load(ctx, args.search_import, args.source)
        return r, (f"{r['status']}：进草稿池 {r['valid']} 条，不合格 {len(r['rejected'])} 条"
                   + "".join(f"\n  {x['key']}：{x['reason']}" for x in r["rejected"]))
    r = search.dry_run(ctx)
    return r, f"输入包 {r['packet_id']}。起草提示词：\n\n{r['draft_prompt']}\n\n筛选提示词（草稿为空）：\n\n{r['select_prompt']}"


def _queue_text(ranked: list[dict]) -> str:
    from .evolve.queue import rank_effect

    def eff(q):
        v, seg = rank_effect(q["effect"])
        return f"分数 {q['score']:.4f}，日差 {v:+.4f} R" + ("（向前验证段）" if seg == "forward_validation" else "")
    if not ranked:
        return "队列为空。"
    return "队列：" + "；".join(
        f"{q['rank']}. {q['candidate_id']}（{q['eval_track']}，"
        + ("未估计" if q["score"] is None else eff(q))
        + "）" for q in ranked)


def _baseline(args, settings, con, scope, registry) -> int:
    from .engine import runner
    from .research import baseline as bl
    from .research import splits
    from .research.run import run_baseline
    log = (lambda m: None) if args.json else (lambda m: print(m, file=sys.stderr, flush=True))
    try:
        if args.jobs < 1:
            raise ConfigError("--jobs 应为正整数")
        r = run_baseline(settings, con, scope, _registry(registry), allow_real_data=args.allow_real_data,
                         skip_power=args.skip_power, jobs=args.jobs if registry is None else 1, log=log)
    except ConfigError as e:
        _emit({"ok": False, "status": "ERROR", "error": "CONFIG", "message": str(e)}, args.json, f"错误：{e}")
        return 2
    except (runner.ReplayRefused, splits.SplitError, bl.BaselineError) as e:
        _emit({"ok": False, "status": "REFUSED", "error": type(e).__name__, "message": str(e)}, args.json, f"拒绝：{e}")
        return 1
    t = r["total"]
    num = lambda x, nd=3: "—" if x is None else f"{float(x):.{nd}f}"       # noqa: E731
    lines = [f"基线 {r['baseline_id']}：{r['status']}" + ("（复用已冻结的结果）" if r["reused"] else "")
             + ("  [FIXTURE_ONLY]" if "FIXTURE_ONLY" in r["flags"] else ""),
             f"合计：{t['days']} 个有效交易日，{t['trades']} 笔交易，净盈亏 ${float(t['net_usd']):,.2f}，"
             f"净 R／日 {num(t['net_r_per_day'], 4)}，胜率 {num(t['win_rate'], 3)}，"
             f"PF {'不可估' if t['profit_factor'] is None else num(t['profit_factor'], 2)}。",
             f"切分：胶囊 {r['splits']['capsules']} 个，按默认流程可评测 {r['splits']['candidates_supported']} 个候选。"]
    if r["power"]:
        lines.append("短窗正式资格：" + "；".join(f"{k} {v['eligibility']}" for k, v in r["power"].items()))
    if r.get("power_note"):
        lines.append(r["power_note"])
    lines += [f"报告：{v}" for k, v in r["reports"].items() if k in ("baseline", "power")]
    lines.append("这是纸面模拟，不是投资建议。")
    _emit(r, args.json, "\n".join(lines))
    return 0 if r["ok"] else 1


def _account(args, manual_cfg) -> str | None:
    return args.account or manual_cfg.default_account_id


def _snapshot_time(con, account_id: str) -> int | None:
    r = con.execute("SELECT MAX(fetched_at_utc) FROM broker_snapshots WHERE account_id=?", (account_id,)).fetchone()
    return r[0]


def _plan(args, settings, con, scope, registry) -> int:
    import time

    from .engine.config import load_risk
    from .manual import plans
    from .manual.config import load_manual
    from .strategies.registry import default_registry

    from .manual import common
    from .manual.config import risk_for_account
    manual_cfg, risk_cfg = load_manual(settings.project_root), load_risk(settings.project_root)
    strategy = (registry or default_registry()).get(scope.strategy_family)
    now = int(time.time())

    def px(t, cid):                                   # 每份计划按它自己品种的 tick 显示价格
        return "无" if t is None else str(t * common.instrument_of(settings, cid).tick_size)
    try:
        if args.list:
            plans.expire_due(con, now)
            rows = plans.list_plans(con, args.account)
            text = "\n".join(f"{r['plan_id']}  {r['status']:<16} {r['contract_id']} {r['side']} {r['quantity']}  "
                             f"入场 {px(r['entry_ticks'], r['contract_id'])} 止损 {px(r['stop_ticks'], r['contract_id'])} "
                             f"目标 {px(r['target_ticks'], r['contract_id'])}  "
                             f"{r['conclusion'] or ''}" for r in rows) or "没有计划。"
            _emit({"plans": rows}, args.json, text)
            return 0
        if args.cancel:
            r = plans.cancel(con, args.cancel, now)
            _emit(r, args.json, f"{r['plan_id']} 已取消。")
            return 0
        if args.activate:
            p = plans.get(con, args.activate)
            _refresh_snapshot(settings, con, p["account_id"], scope, strategy, manual_cfg)
            r = plans.activate(settings, con, args.activate, scope=scope, strategy=strategy,
                               risk_cfg=risk_for_account(settings.project_root, p["account_id"], base=risk_cfg),
                               manual_cfg=manual_cfg, now_utc=now,
                               snapshot_fetched_at=_snapshot_time(con, p["account_id"]))
            text = (f"{r['plan_id']} 已激活，已预留风险预算。" if r["status"] == "ACTIVE" else
                    f"{r['plan_id']} 没有激活，保持 DRAFT：{r['check']['risk_reason'] or r['check']['conclusion']}。")
            _emit(r, args.json, text + "\n" + r["check"]["summary"] + _knowledge_lines(r))
            return 0 if r["status"] == "ACTIVE" else 1
        account = _account(args, manual_cfg)
        if not account:
            raise plans.PlanError("没有账户标识：用 --account 指定，或在 config/manual.yaml 里填 default_account_id")
        inp = plans.parse_quick(args.tokens, settings, sessions.trading_day_at(now))
        if inp.instrument_root != scope.instrument_root:
            scope = parse_scope(f"{scope.strategy_family}:{inp.instrument_root}:{scope.session_type}:{scope.timeframe}",
                                settings)
        _refresh_snapshot(settings, con, account, scope, strategy, manual_cfg)
        r = plans.create(settings, con, account_id=account, scope=scope, strategy=strategy, inp=inp,
                         risk_cfg=risk_for_account(settings.project_root, account, base=risk_cfg),
                         manual_cfg=manual_cfg, now_utc=now, snapshot_fetched_at=_snapshot_time(con, account))
        text = (f"计划 {r['plan_id']}（DRAFT，未预留预算）：{inp.instrument_root} 解析为实际合约 {r['contract_id']}。\n"
                f"{r['check']['summary']}{_knowledge_lines(r)}\n激活：python -m trading_agent plan --activate {r['plan_id']}")
        _emit(r, args.json, text)
        return 0
    except (plans.PlanError, ConfigError) as e:
        _emit({"status": "ERROR", "error": "PLAN", "message": str(e)}, args.json, f"错误：{e}")
        return 2


def _knowledge_lines(r: dict) -> str:
    """计划输出里的知识库提醒（UNVALIDATED，只提醒）。没有知识库部分时为空。"""
    k = r.get("knowledge")
    if not k:
        return ""
    if k["status"] != "OK":
        return f"\n知识库提醒：不可用（{k.get('error')}），预检结论不受影响。"
    insufficient = [x["id"] for x in k["rules"] if x["status"] == "INSUFFICIENT_INPUT"]
    head = (f"\n知识库提醒（{k['kb_version']}，UNVALIDATED，只提醒，不改结论）：" +
            (f"{len(k['reminders'])} 条" if k["reminders"] else "没有") +
            (f"；输入不足 {'、'.join(insufficient)}" if insufficient else ""))
    return head + "".join(f"\n- {m['text']}" for m in k["reminders"])


def _broker_adapter(settings, account):
    """按 config/accounts.yaml 里登记的券商选只读适配器。没登记的账户读快照文件。"""
    from .manual.broker import FileSnapshotAdapter
    from .manual.config import load_accounts
    if (load_accounts(settings.project_root).get(account) or {}).get("broker") == "alpaca":
        from .manual import alpaca as alpaca_mod
        return alpaca_mod.adapter_for(settings, account)
    return FileSnapshotAdapter(settings)


def _refresh_snapshot(settings, con, account, scope, strategy, manual_cfg) -> None:
    """登记或激活计划前，先读一次账户（只对登记了 Alpaca 的账户）。读不到不报错：预检会如实说账户状态未知。"""
    from .manual import watch as watch_mod
    from .manual.config import load_accounts, risk_for_account
    if (load_accounts(settings.project_root).get(account) or {}).get("broker") != "alpaca":
        return
    try:
        watch_mod.poll_once(settings, con, _broker_adapter(settings, account), account, scope=scope, strategy=strategy,
                            risk_cfg=risk_for_account(settings.project_root, account), manual_cfg=manual_cfg,
                            interval_seconds=settings.watch["poll_interval_seconds"])
    except Exception:  # noqa: BLE001
        pass


def _watch(args, settings, con, scope, registry, adapter) -> int:
    from .engine.config import load_risk
    from .manual import watch as watch_mod
    from .manual.broker import FileSnapshotAdapter
    from .manual.config import load_manual
    from .strategies.registry import default_registry

    manual_cfg, risk_cfg = load_manual(settings.project_root), load_risk(settings.project_root)
    account = _account(args, manual_cfg)
    if not account:
        _emit({"status": "ERROR", "error": "CONFIG", "message": "没有账户标识"}, args.json,
              "错误：没有账户标识：用 --account 指定，或在 config/manual.yaml 里填 default_account_id")
        return 2
    def current_interval() -> int:
        """命令行 > 控制通道的 watch-interval > 已生效的 Memory 偏好 > config/watch.yaml。"""
        override = args.interval
        if override is None:
            from .ops import state as ops_state
            override = (ops_state.get(con, "watch_interval_override") or {}).get("seconds")
        if override is None:
            from .memory import context as mctx
            override = mctx.preferences(settings, con, scope).get("watch_poll_interval_seconds")
        return watch_mod.resolve_interval(settings.watch, override)

    try:
        interval = current_interval()
    except ValueError as e:
        _emit({"status": "ERROR", "error": "CONFIG", "message": str(e)}, args.json, f"错误：{e}")
        return 2
    strategy = (registry or default_registry()).get(scope.strategy_family)
    adapter = adapter or _broker_adapter(settings, account)
    from .manual.config import risk_for_account
    risk_cfg = risk_for_account(settings.project_root, account, base=risk_cfg)

    def poll():
        nonlocal interval
        try:
            interval = current_interval()
        except ValueError:
            pass                                      # 覆盖值不合法时沿用上一轮的间隔
        r = watch_mod.poll_once(settings, con, adapter, account, scope=scope, strategy=strategy, risk_cfg=risk_cfg,
                                manual_cfg=manual_cfg, interval_seconds=interval)
        try:                                          # 纪律提醒即时推送，不进日终摘要
            from .ops import alerts as ops_alerts
            from .ops.config import load_ops
            ocfg = load_ops(settings.project_root)
            ops_alerts.dispatch(con, ocfg, ops_alerts.notifier_for(settings, ocfg))
        except Exception as e:  # noqa: BLE001 — 推送失败不影响提醒本身（已写进 alerts 表）
            r["dispatch_error"] = f"{type(e).__name__}: {e}"
        return r

    def emit(r):
        lines = [f"[watch] {r['as_of_utc']} 账户 {account} 间隔 {interval}s 状态 {r['status']}"
                 + (f"（{r['message']}）" if r.get("message") else "")]
        lines += [f"  [{a['level']}] {a['message']} 数据时点 {a['data_as_of_utc']}。" for a in r["alerts"]]
        _emit(r, args.json, "\n".join(lines))

    try:
        watch_mod.run_loop(poll, interval, iterations=1 if args.once else None, emit=emit, interval_fn=lambda: interval)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())

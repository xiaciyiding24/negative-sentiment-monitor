"""
命令行入口 - 把扫描/分析/投诉/报告/调度能力暴露为本地命令

用法示例：
  python cli.py init
  python cli.py monitor add --name 阿里巴巴 --type company --keywords 阿里巴巴,淘宝
  python cli.py scan --keywords 阿里巴巴 --platforms weibo,zhihu
  python cli.py negatives --severity urgent --today
  python cli.py report --days 1
  python cli.py complain 3
  python cli.py schedule set --name 每日扫描 --freq daily --time 09:00
  python cli.py status
"""
import argparse
import json
import sys
from pathlib import Path

# 保证从任意 cwd 运行均可导入同目录模块
sys.path.insert(0, str(Path(__file__).resolve().parent))

from scan_pipeline import ScanPipeline, resolve_data_path  # noqa: E402
from daily_report import DailyReportGenerator  # noqa: E402


def _print_json(obj):
    """统一 JSON 输出（中文不转义）"""
    print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))


# ---- monitor ----

def cmd_monitor(args):
    from config_manager import ConfigManager
    cm = ConfigManager(resolve_data_path("data/monitors.json"))
    if args.action == "add":
        keywords = ([k.strip() for k in args.keywords.split(",") if k.strip()]
                    if args.keywords else [args.name])
        m = cm.add_monitor(
            name=args.name, type=args.type,
            keywords=keywords,
            aliases=[k.strip() for k in (args.aliases or "").split(",") if k.strip()],
        )
        _print_json({"ok": True, "monitor": m})
    elif args.action == "list":
        rows = cm.get_monitors(enabled_only=not args.all)
        _print_json({"count": len(rows), "monitors": rows})
    elif args.action == "remove":
        ok = cm.delete_monitor(args.monitor_id)
        _print_json({"ok": ok})
    else:
        print("未知子命令，支持 add/list/remove")


# ---- scan ----

def cmd_scan(args):
    platforms = ([p.strip() for p in args.platforms.split(",")]
                 if args.platforms else None)
    keywords = ([k.strip() for k in args.keywords.split(",")]
                if args.keywords else None)
    with ScanPipeline(use_cache=not args.no_cache) as pipe:
        summary = pipe.run_scan(
            keywords=keywords,
            platforms=platforms,
            monitor_name=args.monitor,
            max_results=args.max,
            alert=not args.no_alert,
            max_workers=args.workers,
        )
    _print_json(summary)


# ---- negatives ----

def cmd_negatives(args):
    with ScanPipeline() as pipe:
        rows = pipe.get_negatives(
            severity=args.severity, today_only=args.today,
            monitor=args.monitor, limit=args.limit,
        )
    _print_json({"count": len(rows), "items": rows})


# ---- report ----

def cmd_report(args):
    gen = DailyReportGenerator()
    try:
        out = gen.generate(days=args.days, monitor=args.monitor,
                           with_charts=not args.no_charts)
    finally:
        gen.close()
    _print_json(out)


# ---- complain ----

def cmd_complain(args):
    from complaint_strategy import ComplaintStrategyEngine
    with ScanPipeline() as pipe:
        rows = pipe.db.fetchall(
            "SELECT * FROM negative_items WHERE id = ?", (args.item_id,)
        )
        if not rows:
            _print_json({"error": f"负面条目不存在: {args.item_id}"})
            return
        item = rows[0]
        engine = ComplaintStrategyEngine()
        plan = engine.analyze_and_generate({
            "title": item["title"],
            "content": item["content"] or "",
            "platform": item["platform"],
            "url": item["url"] or "",
        })
    plan["negative_item_id"] = args.item_id
    _print_json(plan)


# ---- schedule ----

def cmd_schedule(args):
    from scheduler import Scheduler
    sch = Scheduler(resolve_data_path("data/schedule_config.json"))
    if args.action == "set":
        task = sch.add_task(
            name=args.name, frequency=args.freq, time=args.time,
            platforms=[p.strip() for p in (args.platforms or "all").split(",")],
            day=args.day,
        )
        installed = False
        if args.install:
            installed = sch.install_windows_task(task["id"])
        _print_json({"ok": True, "task": task, "windows_task_installed": installed})
    elif args.action == "list":
        tasks = sch.get_tasks()
        _print_json({"count": len(tasks), "tasks": tasks})
    else:
        print("未知子命令，支持 set/list")


# ---- status ----

def cmd_status(args):
    from config_manager import ConfigManager
    from scheduler import Scheduler
    from cache_manager import CacheManager
    from search_engine import SearchEngine

    cm = ConfigManager(resolve_data_path("data/monitors.json"))
    sch = Scheduler(resolve_data_path("data/schedule_config.json"))
    cache = CacheManager(str(__import__("scan_pipeline").DATA_DIR / "search_cache.json"))

    db_ok = False
    db_stats = {}
    try:
        with ScanPipeline() as pipe:
            db_ok = True
            db_stats = {
                "monitors": len(pipe.db.fetchall("SELECT id FROM monitors")),
                "scan_results": len(pipe.db.fetchall("SELECT id FROM scan_results")),
                "negative_items": len(pipe.db.fetchall("SELECT id FROM negative_items")),
            }
    except Exception as e:
        db_stats = {"error": str(e)}

    capabilities = {}
    for name, crawler in SearchEngine({}).crawlers.items():
        cap = getattr(crawler, "capability", None)
        capabilities[name] = cap or {"mode": "degraded",
                                     "note": "降级模板，未实装在线通道"}

    _print_json({
        "version": "3.0.0",
        "database_ready": db_ok,
        "db_stats": db_stats,
        "monitors_configured": len(cm.get_monitors()),
        "scheduled_tasks": len(sch.get_tasks()),
        "cache": cache.stats(),
        "platform_capabilities": capabilities,
    })


# ---- init ----

def cmd_init(args):
    """初始化数据目录、数据库与默认配置"""
    created = []
    for name in ("data", "knowledge_base", "data/exports"):
        p = Path(resolve_data_path(name)) if not str(name).endswith("knowledge_base") \
            else Path(name)
        if not p.exists():
            p.mkdir(parents=True)
            created.append(str(p))
    with ScanPipeline() as pipe:
        n_monitors = len(pipe.config_manager.get_monitors())
    _print_json({
        "ok": True,
        "created": created,
        "monitors": n_monitors,
        "message": "初始化完成。用 monitor add 添加监控对象，scan 开始扫描。",
    })


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="negative-sentiment-monitor",
        description="负面舆情监控与一键投诉处理 CLI (v3.0.0)"
    )
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("init", help="初始化数据目录与数据库")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("monitor", help="监控对象管理")
    p.add_argument("action", choices=["add", "list", "remove"])
    p.add_argument("--name")  # add 时必填
    p.add_argument("--type", default="company",
                   choices=["company", "person", "product", "keyword"])
    p.add_argument("--keywords", help="逗号分隔")
    p.add_argument("--aliases", help="逗号分隔")
    p.add_argument("--monitor-id")
    p.add_argument("--all", action="store_true", help="含未启用对象")
    p.set_defaults(func=cmd_monitor)

    p = sub.add_parser("scan", help="执行一次扫描")
    p.add_argument("--keywords", help="逗号分隔；不传则扫描全部启用监控")
    p.add_argument("--platforms", help="逗号分隔；不传则所有已注册采集位")
    p.add_argument("--monitor", help="按监控对象名扫描")
    p.add_argument("--max", type=int, default=20, help="每平台最大结果数")
    p.add_argument("--workers", type=int, default=6, help="并行线程数")
    p.add_argument("--no-cache", action="store_true")
    p.add_argument("--no-alert", action="store_true")
    p.set_defaults(func=cmd_scan)

    p = sub.add_parser("negatives", help="查询负面舆情")
    p.add_argument("--severity", choices=["urgent", "serious", "normal"])
    p.add_argument("--today", action="store_true")
    p.add_argument("--monitor")
    p.add_argument("--limit", type=int, default=100)
    p.set_defaults(func=cmd_negatives)

    p = sub.add_parser("report", help="日报导出（实验性；Excel+Word+图表，已知字段对齐缺陷）")
    p.add_argument("--days", type=int, default=1)
    p.add_argument("--monitor")
    p.add_argument("--no-charts", action="store_true")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("complain", help="对负面条目生成投诉方案")
    p.add_argument("item_id", type=int, help="negative_items 表 id")
    p.set_defaults(func=cmd_complain)

    p = sub.add_parser("schedule", help="定时任务")
    p.add_argument("action", choices=["set", "list"])
    p.add_argument("--name")
    p.add_argument("--freq", default="daily",
                   choices=["daily", "weekly", "biweekly", "monthly"])
    p.add_argument("--time", default="09:00")
    p.add_argument("--day", type=int, help="weekly=周几(0-6) monthly=几号")
    p.add_argument("--platforms", default="all")
    p.add_argument("--install", action="store_true", help="注册 Windows 计划任务")
    p.set_defaults(func=cmd_schedule)

    p = sub.add_parser("status", help="系统状态总览")
    p.set_defaults(func=cmd_status)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 1
    try:
        args.func(args)
        return 0
    except ValueError as e:
        print(f"[错误] {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
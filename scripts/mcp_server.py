"""
MCP 服务器 - 以 stdio JSON-RPC 2.0 暴露负面舆情监控核心能力

协议：逐行读取 JSON-RPC 请求，支持 initialize / tools/list / tools/call，
符合 MCP (Model Context Protocol) stdio 传输约定，可在任意支持 MCP 的
客户端中挂载：

  python scripts/mcp_server.py

工具共 20 个：监控管理 4、扫描分析 5、投诉 4、报告 2、调度 2、
知识库 1、状态 2。
"""
import io
import json
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scan_pipeline import ScanPipeline, resolve_data_path, DATA_DIR  # noqa: E402

SERVER_INFO = {
    "name": "negative-sentiment-monitor",
    "version": "3.0.0",
}

PROTOCOL_VERSION = "2024-11-05"


# ---------- 工具实现（inputSchema 简化为 JSON Schema 子集） ----------

TOOLS = [
    # 监控管理
    {
        "name": "add_monitor",
        "description": "添加监控对象（公司/关键人/产品/关键词）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "监控对象名称"},
                "type": {"type": "string", "enum": ["company", "person", "product", "keyword"]},
                "keywords": {"type": "array", "items": {"type": "string"}},
                "aliases": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["name"],
        },
    },
    {
        "name": "list_monitors",
        "description": "列出全部监控对象",
        "inputSchema": {"type": "object", "properties": {
            "enabled_only": {"type": "boolean"}},
            "required": []},
    },
    {
        "name": "update_monitor",
        "description": "更新监控对象属性（keywords/aliases/enabled 等）",
        "inputSchema": {"type": "object", "properties": {
            "monitor_id": {"type": "string"},
            "fields": {"type": "object", "description": "要更新的键值"}},
            "required": ["monitor_id", "fields"]},
    },
    {
        "name": "remove_monitor",
        "description": "删除监控对象",
        "inputSchema": {"type": "object", "properties": {
            "monitor_id": {"type": "string"}},
            "required": ["monitor_id"]},
    },
    # 扫描分析
    {
        "name": "run_scan",
        "description": "执行一次全流程扫描：并行搜索→情感分析→去重入库→转载注册→告警",
        "inputSchema": {"type": "object", "properties": {
            "keywords": {"type": "array", "items": {"type": "string"}},
            "platforms": {"type": "array", "items": {"type": "string"}},
            "monitor_name": {"type": "string"},
            "max_results": {"type": "integer", "default": 20},
            "use_cache": {"type": "boolean", "default": True},
            "alert": {"type": "boolean", "default": True},
        }, "required": []},
    },
    {
        "name": "get_negatives",
        "description": "查询负面舆情条目",
        "inputSchema": {"type": "object", "properties": {
            "severity": {"type": "string", "enum": ["urgent", "serious", "normal"]},
            "today_only": {"type": "boolean"},
            "monitor": {"type": "string"},
            "limit": {"type": "integer", "default": 100},
        }, "required": []},
    },
    {
        "name": "analyze_text",
        "description": "对任意文本做情感分析（负面判定+严重度+命中词）",
        "inputSchema": {"type": "object", "properties": {
            "text": {"type": "string"},
            "target_keywords": {"type": "array", "items": {"type": "string"}},
        }, "required": ["text"]},
    },
    {
        "name": "fact_check",
        "description": "硬性错误检测：数值矛盾/名称错误/时间错误/状态错误",
        "inputSchema": {"type": "object", "properties": {
            "content": {"type": "string"},
            "company_data": {"type": "object"},
        }, "required": ["content"]},
    },
    {
        "name": "spread_track",
        "description": "注册原文并检测转载/舆情演绎",
        "inputSchema": {"type": "object", "properties": {
            "url": {"type": "string"},
            "title": {"type": "string"},
            "content": {"type": "string"},
            "platform": {"type": "string"},
            "author": {"type": "string"},
        }, "required": ["url", "title", "content", "platform"]},
    },
    # 投诉
    {
        "name": "generate_complaint",
        "description": "对负面条目生成最优投诉方案（渠道选择+文案+成功率预估）",
        "inputSchema": {"type": "object", "properties": {
            "negative_item_id": {"type": "integer"},
        }, "required": ["negative_item_id"]},
    },
    {
        "name": "quick_eliminate",
        "description": "对多条负面舆情生成快速消除策略（批量+执行顺序）",
        "inputSchema": {"type": "object", "properties": {
            "severity": {"type": "string", "enum": ["urgent", "serious", "normal"]},
            "today_only": {"type": "boolean", "default": True},
        }, "required": []},
    },
    {
        "name": "list_complaints",
        "description": "列出投诉记录及其进度",
        "inputSchema": {"type": "object", "properties": {
            "status": {"type": "string"},
            "limit": {"type": "integer", "default": 50},
        }, "required": []},
    },
    {
        "name": "update_progress",
        "description": "更新投诉状态与进度备注",
        "inputSchema": {"type": "object", "properties": {
            "complaint_id": {"type": "integer"},
            "status": {"type": "string"},
            "note": {"type": "string"},
        }, "required": ["complaint_id", "status"]},
    },
    # 报告
    {
        "name": "export_report",
        "description": "导出报告：Excel/Word/CSV/TXT",
        "inputSchema": {"type": "object", "properties": {
            "format": {"type": "string", "enum": ["excel", "word", "csv", "txt"], "default": "excel"},
            "days": {"type": "integer", "default": 1},
            "monitor": {"type": "string"},
        }, "required": []},
    },
    {
        "name": "daily_report",
        "description": "日报导出（实验性：输出 Excel/Word/图表；已知字段对齐缺陷，请以 negatives/SQLite 为准）",
        "inputSchema": {"type": "object", "properties": {
            "days": {"type": "integer", "default": 1},
            "monitor": {"type": "string"},
            "with_charts": {"type": "boolean", "default": True},
        }, "required": []},
    },
    # 调度
    {
        "name": "set_schedule",
        "description": "设置定时扫描任务（daily/weekly/biweekly/monthly）",
        "inputSchema": {"type": "object", "properties": {
            "name": {"type": "string"},
            "frequency": {"type": "string", "enum": ["daily", "weekly", "biweekly", "monthly"]},
            "time": {"type": "string", "default": "09:00"},
            "platforms": {"type": "array", "items": {"type": "string"}},
        }, "required": ["name", "frequency"]},
    },
    {
        "name": "list_schedules",
        "description": "列出定时任务",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    # 知识库
    {
        "name": "sync_knowledge",
        "description": "把报告/数据备份到知识库（local/ima/dify/obsidian）",
        "inputSchema": {"type": "object", "properties": {
            "title": {"type": "string"},
            "content": {"type": "string"},
            "adapter": {"type": "string", "enum": ["local", "ima", "dify", "obsidian"]},
            "metadata": {"type": "object"},
        }, "required": ["title", "content"]},
    },
    # 状态
    {
        "name": "get_platform_capabilities",
        "description": "全部平台真实可用状态（live=在线实装/degraded=降级模板）",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "get_status",
        "description": "系统状态总览（数据库/监控/调度/缓存统计）",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
]


# ---------- 工具执行 ----------

def tool_implementation(name: str, args: dict) -> dict:
    """执行工具调用，返回结构化结果"""
    if name == "add_monitor":
        from config_manager import ConfigManager
        cm = ConfigManager(resolve_data_path("data/monitors.json"))
        m = cm.add_monitor(
            name=args["name"], type=args.get("type", "company"),
            keywords=args.get("keywords", []),
            aliases=args.get("aliases", []),
        )
        return {"ok": True, "monitor": m}

    if name == "list_monitors":
        from config_manager import ConfigManager
        cm = ConfigManager(resolve_data_path("data/monitors.json"))
        rows = cm.get_monitors(enabled_only=args.get("enabled_only", False))
        return {"count": len(rows), "monitors": rows}

    if name == "update_monitor":
        from config_manager import ConfigManager
        cm = ConfigManager(resolve_data_path("data/monitors.json"))
        m = cm.update_monitor(args["monitor_id"], **args["fields"])
        return {"ok": m is not None, "monitor": m}

    if name == "remove_monitor":
        from config_manager import ConfigManager
        cm = ConfigManager(resolve_data_path("data/monitors.json"))
        return {"ok": cm.delete_monitor(args["monitor_id"])}

    if name == "run_scan":
        with ScanPipeline(use_cache=args.get("use_cache", True)) as pipe:
            return pipe.run_scan(
                keywords=args.get("keywords"),
                platforms=args.get("platforms"),
                monitor_name=args.get("monitor_name"),
                max_results=args.get("max_results", 20),
                alert=args.get("alert", True),
            )

    if name == "get_negatives":
        with ScanPipeline() as pipe:
            rows = pipe.get_negatives(
                severity=args.get("severity"),
                today_only=args.get("today_only", False),
                monitor=args.get("monitor"),
                limit=args.get("limit", 100),
            )
        return {"count": len(rows), "items": rows}

    if name == "analyze_text":
        from sentiment_analyzer import SentimentAnalyzer
        analyzer = SentimentAnalyzer(str(DATA_DIR / "sentiment_dict.json"))
        return analyzer.analyze(args["text"], args.get("target_keywords"))

    if name == "fact_check":
        from fact_checker import FactChecker
        fc = FactChecker()
        return fc.check_all(args["content"], args.get("company_data") or {})

    if name == "spread_track":
        from spread_tracker import SpreadTracker
        with ScanPipeline() as pipe:
            tracker = pipe.tracker
            oid = tracker.register_original(
                url=args["url"], title=args["title"],
                content=args["content"], platform=args["platform"],
                author=args.get("author"),
            )
            reposts = tracker.detect_repost(args["title"], args["content"])
            derivations = tracker.detect_derivation(args["title"], args["content"])
        return {"original_id": oid, "reposts": reposts,
                "derivations": derivations}

    if name == "generate_complaint":
        from complaint_strategy import ComplaintStrategyEngine
        with ScanPipeline() as pipe:
            rows = pipe.db.fetchall(
                "SELECT * FROM negative_items WHERE id = ?",
                (args["negative_item_id"],))
        if not rows:
            raise ValueError(f"负面条目不存在: {args['negative_item_id']}")
        item = rows[0]
        engine = ComplaintStrategyEngine()
        return engine.analyze_and_generate({
            "title": item["title"], "content": item["content"] or "",
            "platform": item["platform"], "url": item["url"] or "",
        })

    if name == "quick_eliminate":
        from complaint_strategy import (
            ComplaintStrategyEngine, QuickEliminationStrategy)
        with ScanPipeline() as pipe:
            items = pipe.get_negatives(
                severity=args.get("severity"),
                today_only=args.get("today_only", True),
                limit=50,
            )
        engine = ComplaintStrategyEngine()
        strategy = QuickEliminationStrategy(engine)
        return strategy.generate_strategy([
            {"title": it["title"], "content": it["content"] or "",
             "platform": it["platform"], "url": it["url"] or ""}
            for it in items
        ])

    if name == "list_complaints":
        with ScanPipeline() as pipe:
            sql = "SELECT * FROM complaints"
            params = []
            if args.get("status"):
                sql += " WHERE status = ?"
                params.append(args["status"])
            sql += " ORDER BY created_at DESC LIMIT ?"
            params.append(args.get("limit", 50))
            rows = pipe.db.fetchall(sql, tuple(params))
            for r in rows:
                r["progress"] = pipe.db.get_complaint_progress(r["id"])
        return {"count": len(rows), "complaints": rows}

    if name == "update_progress":
        from complaint_submitter import ComplaintTracker
        with ScanPipeline() as pipe:
            tracker = ComplaintTracker(pipe.db)
            tracker.update_status(args["complaint_id"], args["status"],
                                  args.get("note"), "mcp")
        return {"ok": True}

    if name == "export_report":
        from daily_report import DailyReportGenerator
        fmt = args.get("format", "excel")
        gen = DailyReportGenerator()
        try:
            data = gen.collect_data(days=args.get("days", 1),
                                    monitor=args.get("monitor"))
        finally:
            gen.close()
        rows = [DailyReportGenerator._flatten(r) for r in data["items"]]
        if not rows:
            return {"ok": False, "message": "统计窗口内没有负面记录"}
        from export_manager import ExcelExporter, WordExporter
        out_dir = str(DATA_DIR / "exports")
        if fmt == "excel":
            path = ExcelExporter(out_dir).export_sentiment_data(rows)
        elif fmt == "word":
            path = WordExporter(out_dir).export_sentiment_report(
                DailyReportGenerator._build_word_payload(data))
        elif fmt in ("csv", "txt"):
            path = ExcelExporter(out_dir)._export_to_csv(rows)
        else:
            raise ValueError(f"不支持的格式: {fmt}")
        return {"ok": True, "path": path, "count": len(rows)}

    if name == "daily_report":
        from daily_report import DailyReportGenerator
        gen = DailyReportGenerator()
        try:
            return gen.generate(days=args.get("days", 1),
                                monitor=args.get("monitor"),
                                with_charts=args.get("with_charts", True))
        finally:
            gen.close()

    if name == "set_schedule":
        from scheduler import Scheduler
        sch = Scheduler(resolve_data_path("data/schedule_config.json"))
        task = sch.add_task(
            name=args["name"], frequency=args["frequency"],
            time=args.get("time", "09:00"),
            platforms=args.get("platforms", ["all"]),
        )
        return {"ok": True, "task": task}

    if name == "list_schedules":
        from scheduler import Scheduler
        sch = Scheduler(resolve_data_path("data/schedule_config.json"))
        tasks = sch.get_tasks()
        return {"count": len(tasks), "tasks": tasks}

    if name == "sync_knowledge":
        from knowledge_sync import KnowledgeSync
        ks = KnowledgeSync(str(DATA_DIR / "kb_config.json"))
        adapter = ks.get_adapter(args.get("adapter")) or ks.get_adapter()
        if adapter is None:
            raise ValueError("没有可用的知识库适配器，请先在 kb_config.json 配置")
        ok = adapter.upload_document(args["title"], args["content"],
                                     args.get("metadata"))
        return {"ok": ok, "adapter": type(adapter).__name__}

    if name == "get_platform_capabilities":
        from search_engine import SearchEngine
        return {"platforms": SearchEngine({}).get_capabilities()}

    if name == "get_status":
        from config_manager import ConfigManager
        from scheduler import Scheduler
        from cache_manager import CacheManager
        cm = ConfigManager(resolve_data_path("data/monitors.json"))
        sch = Scheduler(resolve_data_path("data/schedule_config.json"))
        cache = CacheManager(str(DATA_DIR / "search_cache.json"))
        with ScanPipeline() as pipe:
            stats = {
                "monitors": len(pipe.db.fetchall("SELECT id FROM monitors")),
                "scan_results": len(pipe.db.fetchall("SELECT id FROM scan_results")),
                "negative_items": len(pipe.db.fetchall("SELECT id FROM negative_items")),
                "complaints": len(pipe.db.fetchall("SELECT id FROM complaints")),
            }
        return {"version": "3.0.0", "db_stats": stats,
                "monitors_configured": len(cm.get_monitors()),
                "scheduled_tasks": len(sch.get_tasks()),
                "cache": cache.stats()}

    raise ValueError(f"未知工具: {name}")


# ---------- JSON-RPC 协议层 ----------

def handle_request(req: dict) -> dict:
    """处理单条 JSON-RPC 请求，返回响应 dict"""
    method = req.get("method", "")
    req_id = req.get("id")

    def reply(result=None, error=None):
        if req_id is None:
            return {}  # notification，不回包
        resp = {"jsonrpc": "2.0", "id": req_id}
        if error is not None:
            resp["error"] = error
        else:
            resp["result"] = result
        return resp

    if method == "initialize":
        return reply({
            "protocolVersion": PROTOCOL_VERSION,
            "serverInfo": SERVER_INFO,
            "capabilities": {"tools": {}},
        })

    if method in ("notifications/initialized", "initialized"):
        return reply()  # notification

    if method == "tools/list":
        return reply({"tools": TOOLS})

    if method == "tools/call":
        params = req.get("params") or {}
        tool_name = params.get("name", "")
        arguments = params.get("arguments") or {}
        try:
            data = tool_implementation(tool_name, arguments)
            return reply({
                "content": [{
                    "type": "text",
                    "text": json.dumps(data, ensure_ascii=False, default=str),
                }],
                "isError": False,
            })
        except Exception as e:
            return reply({
                "content": [{
                    "type": "text",
                    "text": f"{type(e).__name__}: {e}\n{traceback.format_exc(limit=3)}",
                }],
                "isError": True,
            })

    return reply(None, {"code": -32601, "message": f"Method not found: {method}"})


def serve(stdin=None, stdout=None):
    """stdio 主循环：逐行读 JSON 请求，写回 JSON 响应"""
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as e:
            resp = {"jsonrpc": "2.0", "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {e}"}}
        else:
            resp = handle_request(req)
        if resp:
            stdout.write(json.dumps(resp, ensure_ascii=False, default=str) + "\n")
            stdout.flush()


if __name__ == "__main__":
    serve(io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8"),
          io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8"))
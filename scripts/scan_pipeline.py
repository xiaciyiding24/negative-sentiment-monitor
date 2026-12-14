"""
扫描编排管线 - 对已注册采集位做搜索、情感分析、源头/传播/核实参考、入库、转载追踪与告警尝试

v3.0 完整链路：
  并行搜索(带TTL缓存) -> URL指纹去重 -> 情感分析 -> 源头溯源 -> 内容交叉核实
  -> 负面入库 -> 转载注册 -> 告警尝试(webhook/SMTP) -> 扫描摘要（不自动生成或提交投诉）
"""
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from database import Database
from config_manager import ConfigManager
from search_engine import SearchEngine
from sentiment_analyzer import SentimentAnalyzer
from cache_manager import CacheManager, url_fingerprint
from spread_tracker import SpreadTracker
from scheduler import Scheduler

# v3.0: 溯源核实模块（可选，缺失时降级跳过）
try:
    from source_tracer import SourceIdentifier, OriginTracer, ContentVerifier
    _HAS_SOURCE_TRACER = True
except ImportError:
    _HAS_SOURCE_TRACER = False

# 事实核实增强
try:
    from fact_checker import FactChecker
    _HAS_FACT_CHECKER = True
except ImportError:
    _HAS_FACT_CHECKER = False

# skill 包根目录（scripts/ 的上一级），用于把默认相对路径锚定到包内
SKILL_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = SKILL_ROOT / "data"

# 告警级别阈值：达到该严重度的负面条目触发通知
ALERT_SEVERITIES = {"urgent", "serious"}


def resolve_data_path(name: str) -> str:
    """把 data/xxx 相对路径锚定到 skill 包内，CLI 从任意 cwd 运行均可"""
    p = Path(name)
    if p.is_absolute():
        return str(p)
    return str(DATA_DIR / p.name)


class ScanPipeline:
    """扫描编排管线"""

    def __init__(self, db_path: str = None, config: Dict = None,
                 dict_path: str = None, use_cache: bool = True):
        """初始化管线

        Args:
            db_path: SQLite 路径，默认包内 data/monitor.db
            config: 搜索引擎平台配置
            dict_path: 情感词典路径，默认包内 data/sentiment_dict.json
            use_cache: 是否启用搜索结果缓存
        """
        self.db_path = resolve_data_path(db_path) if db_path else str(DATA_DIR / "monitor.db")
        self.db = Database(self.db_path)
        self.config_manager = ConfigManager(resolve_data_path("data/monitors.json"))
        self.engine = SearchEngine(config or {})
        self.dict_path = dict_path or str(DATA_DIR / "sentiment_dict.json")
        self.analyzer = SentimentAnalyzer(self.dict_path)
        self.cache = CacheManager(str(DATA_DIR / "search_cache.json")) if use_cache else None
        self.tracker = SpreadTracker(db=self.db)
        self.scheduler = Scheduler(resolve_data_path("data/schedule_config.json"))

        # v3.0: 溯源核实组件
        self.source_identifier = SourceIdentifier() if _HAS_SOURCE_TRACER else None
        self.origin_tracer = OriginTracer(db=self.db) if _HAS_SOURCE_TRACER else None
        self.content_verifier = ContentVerifier() if _HAS_SOURCE_TRACER else None
        self.fact_checker = FactChecker() if _HAS_FACT_CHECKER else None

    # ---- 目标解析 ----

    def _ensure_monitor_row(self, name: str, mtype: str = "keyword") -> int:
        """在 DB monitors 表中确保存在同名监控行，返回其 id

        ConfigManager 用 JSON 存监控配置，DB 表用于关联扫描记录；
        以 (name, type) unique upsert 打通两套存储。
        """
        row = self.db.fetchone(
            "SELECT id FROM monitors WHERE name = ? AND type = ?", (name, mtype)
        )
        if row:
            return row["id"]
        return self.db.insert_monitor(name, mtype, [])

    def resolve_targets(self, keywords: List[str] = None,
                        monitor_name: str = None,
                        monitor_id: str = None) -> List[Dict]:
        """解析扫描目标为 [{key, keywords, monitor_row_id}]

        优先级：显式 keywords > monitor_name/monitor_id（从配置取） > 全部启用监控
        """
        targets = []
        if keywords:
            targets.append({
                "key": monitor_name or "临时关键词",
                "keywords": list(keywords),
            })
        elif monitor_name or monitor_id:
            m = (self.config_manager.get_monitor(monitor_id)
                 if monitor_id else None)
            if m is None and monitor_name:
                for item in self.config_manager.get_monitors():
                    if item.get("name") == monitor_name:
                        m = item
                        break
            if m is None:
                raise ValueError(f"监控对象不存在: {monitor_name or monitor_id}")
            targets.append({
                "key": m["name"],
                "keywords": list(m.get("keywords", []) or [m["name"]]),
            })
        else:
            for m in self.config_manager.get_monitors(enabled_only=True):
                targets.append({
                    "key": m["name"],
                    "keywords": list(m.get("keywords", []) or [m["name"]]),
                })
        return targets

    # ---- 搜索层 ----

    def _search_one_platform(self, platform: str, keyword: str,
                             max_results: int, use_cache: bool) -> Dict:
        """搜索单平台：缓存优先，异常降级为错误记录"""
        cache_key = None
        if use_cache and self.cache:
            cached = self.cache.get(platform, keyword)
            if cached is not None:
                return {"platform": platform, "results": cached,
                        "from_cache": True, "error": None}
        crawler = self.engine.crawlers.get(platform)
        if crawler is None:
            return {"platform": platform, "results": [],
                    "from_cache": False, "error": f"未知平台: {platform}"}
        try:
            results = crawler.search(keyword, max_results) or []
        except Exception as e:
            return {"platform": platform, "results": [],
                    "from_cache": False, "error": str(e)}
        if use_cache and self.cache:
            self.cache.set(platform, keyword, results)
        return {"platform": platform, "results": results,
                "from_cache": False, "error": None}

    def search_all_platforms(self, keyword: str, platforms: List[str] = None,
                             max_results: int = 20, use_cache: bool = True,
                             max_workers: int = 6) -> Dict[str, Dict]:
        """并行搜索多平台

        Returns:
            {platform: {"results": [...], "from_cache": bool, "error": str|None}}
        """
        platform_list = platforms or list(self.engine.crawlers.keys())
        out: Dict[str, Dict] = {}
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {
                pool.submit(self._search_one_platform, p, keyword,
                            max_results, use_cache): p
                for p in platform_list
            }
            for fut in as_completed(futures):
                r = fut.result()
                out[r["platform"]] = r
        return out

    # ---- 主流程 ----

    def run_scan(self, keywords: List[str] = None,
                 platforms: List[str] = None,
                 monitor_name: str = None, monitor_id: str = None,
                 max_results: int = 20, use_cache: bool = True,
                 max_workers: int = 6, alert: bool = True,
                 track_spread: bool = True,
                 trace_source: bool = True,
                 verify_content: bool = True) -> Dict:
        """执行一次完整扫描

        Args:
            trace_source: 是否启用源头溯源（v3.0）
            verify_content: 是否启用内容交叉核实（v3.0）

        Returns:
            扫描摘要 dict（含 platform_stats / negative_items / alerts / source_trace / verification）
        """
        started = datetime.now().isoformat()
        targets = self.resolve_targets(keywords, monitor_name, monitor_id)
        if not targets:
            return {"error": "没有可扫描的目标：请先添加监控对象或传入 keywords",
                    "started_at": started}

        # 已入库 URL 指纹（跨扫描去重）
        seen_fps: Dict[str, str] = {}
        for row in self.db.fetchall("SELECT url FROM negative_items WHERE url IS NOT NULL"):
            seen_fps[url_fingerprint(row["url"])] = "db"

        summary = {
            "started_at": started,
            "finished_at": None,
            "targets": [t["key"] for t in targets],
            "platforms_scanned": 0,
            "platform_stats": {},
            "total_results": 0,
            "duplicates_filtered": 0,
            "negative_count": 0,
            "severity_count": {"urgent": 0, "serious": 0, "normal": 0},
            "negative_items": [],
            "alerts_sent": False,
            "errors": {},
            "source_trace_count": 0,
            "verification_count": 0,
            "source_trace_results": [],
            "verification_results": [],
        }

        for target in targets:
            target_negatives = self._scan_one_target(
                target, platforms, max_results, use_cache, max_workers,
                track_spread, seen_fps, summary,
                trace_source=trace_source, verify_content=verify_content
            )
            summary["negative_items"].extend(target_negatives)

        summary["negative_count"] = len(summary["negative_items"])
        summary["finished_at"] = datetime.now().isoformat()

        # 告警
        if alert and summary["negative_items"]:
            to_alert = [n for n in summary["negative_items"]
                        if n["severity"] in ALERT_SEVERITIES]
            if to_alert:
                self._send_alerts(to_alert, summary)
                summary["alerts_sent"] = True

        return summary

    def _scan_one_target(self, target: Dict, platforms: List[str],
                         max_results: int, use_cache: bool,
                         max_workers: int, track_spread: bool,
                         seen_fps: Dict[str, str], summary: Dict,
                         trace_source: bool = True,
                         verify_content: bool = True) -> List[Dict]:
        """扫描单个目标：搜索 -> 分析 -> 溯源 -> 核实 -> 入库"""
        monitor_row_id = self._ensure_monitor_row(target["key"])
        negatives: List[Dict] = []

        for keyword in target["keywords"]:
            platform_results = self.search_all_platforms(
                keyword, platforms, max_results, use_cache, max_workers
            )
            summary["platforms_scanned"] = max(
                summary["platforms_scanned"], len(platform_results)
            )

            for platform, pr in platform_results.items():
                stat = summary["platform_stats"].setdefault(
                    platform, {"total": 0, "negative": 0, "cached": 0}
                )
                if pr["error"]:
                    summary["errors"][platform] = pr["error"]
                    continue
                if pr["from_cache"]:
                    stat["cached"] += 1

                # URL 指纹去重（库内已有 + 本批内）
                fresh, new_fps = self._dedup(pr["results"], seen_fps)
                summary["duplicates_filtered"] += len(pr["results"]) - len(fresh)
                stat["total"] += len(fresh)
                summary["total_results"] += len(fresh)

                scan_result_id = self.db.insert_scan_result(
                    monitor_row_id, platform, len(fresh), 0
                )

                for item in fresh:
                    analysis = self._analyze_item(item, target["keywords"])
                    if not analysis["is_negative"]:
                        continue

                    # v3.0: 溯头溯源
                    source_info = None
                    if trace_source and self.source_identifier:
                        try:
                            content = f"{item.get('title', '')} {item.get('content', '')}"
                            source_info = self.source_identifier.identify_source(
                                content, item.get("title", ""))
                            summary["source_trace_count"] += 1
                            summary["source_trace_results"].append({
                                "platform": platform,
                                "title": item.get("title", "")[:50],
                                "source": source_info.get("source_name", "未知"),
                                "credibility": source_info.get("credibility", 0),
                                "trace_type": source_info.get("trace_type", "unknown"),
                            })
                        except Exception:
                            pass

                    # v3.0: 传播路径追踪
                    origin_info = None
                    if trace_source and self.origin_tracer:
                        try:
                            content = f"{item.get('title', '')} {item.get('content', '')}"
                            self.origin_tracer.register_content(
                                item.get("url", ""), item.get("title", ""),
                                content, platform, item.get("author", ""),
                                item.get("publish_time"))
                            origin_info = self.origin_tracer.trace_origin(
                                item.get("url", ""), item.get("title", ""),
                                content, platform)
                        except Exception:
                            pass

                    # v3.0: 内容交叉核实（收集到足够来源时执行）
                    verification = None
                    if verify_content and self.content_verifier and len(fresh) >= 2:
                        try:
                            verification = self.content_verifier.cross_verify(
                                pr["results"])
                            summary["verification_count"] += 1
                            summary["verification_results"].append({
                                "platform": platform,
                                "title": item.get("title", "")[:50],
                                "agreement_score": verification.get("agreement_score", 0),
                                "source_count": verification.get("source_count", 0),
                            })
                        except Exception:
                            pass

                    item_id = self._store_negative(
                        scan_result_id, monitor_row_id, platform, item, analysis
                    )
                    stat["negative"] += 1
                    summary["severity_count"][analysis["severity"]] += 1
                    record = {
                        "id": item_id,
                        "monitor": target["key"],
                        "keyword": keyword,
                        "platform": platform,
                        "title": item.get("title", ""),
                        "url": item.get("url", ""),
                        "severity": analysis["severity"],
                        "sentiment_score": analysis["sentiment_score"],
                        "matched_negative": analysis["matched_negative"][:5],
                    }

                    # v3.0: 溯源和核实信息附加到记录
                    if source_info:
                        record["source_name"] = source_info.get("source_name", "未知")
                        record["source_credibility"] = source_info.get("credibility", 0)
                        record["source_trace_type"] = source_info.get("trace_type", "unknown")
                    if origin_info:
                        record["is_original"] = origin_info.get("is_original", None)
                        record["spread_count"] = origin_info.get("spread_count", 0)
                    if verification:
                        record["agreement_score"] = verification.get("agreement_score", 0)
                        record["verification_status"] = verification.get("verification_status", "unknown")
                    negatives.append(record)
                    if track_spread:
                        self._register_for_tracking(item)

                self.db.execute(
                    "UPDATE scan_results SET negative_count = ? WHERE id = ?",
                    (stat["negative"], scan_result_id)
                )

        return negatives

    @staticmethod
    def _dedup(results: List[Dict], seen_fps: Dict[str, str]) -> tuple:
        """按 URL 指纹去重，回写新指纹到 seen_fps"""
        fresh = []
        for item in results:
            fp = url_fingerprint(item.get("url", ""))
            if not fp or fp in seen_fps:
                continue
            seen_fps[fp] = "scan"
            item = dict(item)
            item["url_fingerprint"] = fp
            fresh.append(item)
        return fresh, [it["url_fingerprint"] for it in fresh]

    def _analyze_item(self, item: Dict, target_keywords: List[str]) -> Dict:
        """情感分析单条结果"""
        text = f"{item.get('title', '')} {item.get('content', '')}".strip()
        return self.analyzer.analyze(text, target_keywords)

    def _store_negative(self, scan_result_id: int, monitor_row_id: int,
                        platform: str, item: Dict, analysis: Dict) -> int:
        """负面条目入库"""
        return self.db.insert_negative_item(
            scan_result_id, monitor_row_id, platform,
            title=item.get("title", ""),
            content=item.get("content", ""),
            url=item.get("url", ""),
            author=item.get("author", ""),
            publish_time=item.get("publish_time"),
            sentiment_score=analysis["sentiment_score"],
            severity=analysis["severity"],
            keywords_matched=analysis["matched_keywords"],
        )

    def _register_for_tracking(self, item: Dict):
        """负面内容注册到转载追踪（失败不阻断主流程）"""
        try:
            content = f"{item.get('title', '')} {item.get('content', '')}".strip()
            if len(content) >= 20:
                self.tracker.register_original(
                    url=item.get("url", ""),
                    title=item.get("title", ""),
                    content=content,
                    platform=item.get("platform", ""),
                    author=item.get("author", ""),
                    publish_time=item.get("publish_time"),
                )
        except Exception:
            pass

    def _send_alerts(self, negatives: List[Dict], summary: Dict):
        """发送告警（webhook/邮件，未配置时静默跳过）"""
        lines = []
        for n in negatives[:10]:
            lines.append(
                f"[{n['severity'].upper()}] {n['platform']} | {n['title'][:50]}\n{n['url']}"
            )
        content = (
            f"扫描时间: {summary['started_at']}\n"
            f"扫描结果: {summary['total_results']} 条，负面 {summary['negative_count']} 条"
            f"（紧急 {summary['severity_count']['urgent']} / "
            f"严重 {summary['severity_count']['serious']}）\n\n"
            + "\n\n".join(lines)
        )
        try:
            self.scheduler.send_notification(
                f"【负面舆情告警】发现 {len(negatives)} 条高危舆情", content
            )
        except Exception:
            pass

    # ---- 结果查询 ----

    def get_negatives(self, severity: str = None, today_only: bool = False,
                      monitor: str = None, limit: int = 100) -> List[Dict]:
        """查询负面条目"""
        sql = """SELECT n.*, m.name AS monitor_name
                 FROM negative_items n LEFT JOIN monitors m ON n.monitor_id = m.id
                 WHERE 1=1"""
        params: List = []
        if severity:
            sql += " AND n.severity = ?"
            params.append(severity)
        if today_only:
            sql += " AND date(n.created_at) = date('now', 'localtime')"
        if monitor:
            sql += " AND m.name = ?"
            params.append(monitor)
        sql += " ORDER BY n.created_at DESC LIMIT ?"
        params.append(limit)
        return self.db.fetchall(sql, tuple(params))

    def close(self):
        """关闭数据库连接"""
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False
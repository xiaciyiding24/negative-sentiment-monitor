"""
一键日报模块 - 扫描结果汇总为 Excel + Word + 图表三件套

数据来源为 negative_items 表（当日/近N天），不依赖单次扫描内存态，
可在扫描后独立调用，也可由 CLI / MCP / pipeline 触发。
"""
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

from database import Database
from scan_pipeline import resolve_data_path, DATA_DIR


class DailyReportGenerator:
    """一键日报生成器"""

    def __init__(self, db_path: str = None, output_dir: str = None):
        """初始化

        Args:
            db_path: SQLite 路径，默认包内 data/monitor.db
            output_dir: 报告输出目录，默认包内 data/reports/<日期>
        """
        self.db_path = (resolve_data_path(db_path) if db_path
                        else str(DATA_DIR / "monitor.db"))
        self.db = Database(self.db_path)
        date_tag = datetime.now().strftime("%Y%m%d")
        self.output_dir = Path(output_dir) if output_dir else (
            DATA_DIR / "reports" / date_tag
        )
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def collect_data(self, days: int = 1, monitor: str = None) -> Dict:
        """从库中收集近 N 天负面数据并汇总

        Returns:
            {items, stats: {total, severity, platform, monitor}, window_days}
        """
        since = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        sql = """SELECT n.*, m.name AS monitor_name
                 FROM negative_items n
                 LEFT JOIN monitors m ON n.monitor_id = m.id
                 WHERE date(n.created_at) >= ?
                 ORDER BY n.severity, n.created_at DESC"""
        params: List = [since]
        if monitor:
            sql = sql.replace("ORDER BY",
                              "AND m.name = ? ORDER BY")
            params.append(monitor)
        rows = self.db.fetchall(sql, tuple(params))

        severity_count = {"urgent": 0, "serious": 0, "normal": 0}
        platform_count: Dict[str, int] = {}
        monitor_count: Dict[str, int] = {}
        for r in rows:
            severity_count[r.get("severity") or "normal"] = \
                severity_count.get(r.get("severity") or "normal", 0) + 1
            p = r.get("platform") or "unknown"
            platform_count[p] = platform_count.get(p, 0) + 1
            m = r.get("monitor_name") or "未关联"
            monitor_count[m] = monitor_count.get(m, 0) + 1

        return {
            "items": rows,
            "stats": {
                "total": len(rows),
                "severity": severity_count,
                "platform": platform_count,
                "monitor": monitor_count,
            },
            "window_days": days,
            "generated_at": datetime.now().isoformat(),
        }

    def generate(self, days: int = 1, monitor: str = None,
                 with_charts: bool = True) -> Dict:
        """生成日报三件套

        Returns:
            {"excel": 路径, "word": 路径, "charts": [路径...], "stats": {...}}
        """
        data = self.collect_data(days, monitor)
        result = {"stats": data["stats"], "excel": None, "word": None,
                  "charts": [], "generated_at": data["generated_at"]}

        date_tag = datetime.now().strftime("%Y%m%d_%H%M")

        # Excel 明细
        try:
            from export_manager import ExcelExporter
            exporter = ExcelExporter(str(self.output_dir))
            rows = [self._flatten(r) for r in data["items"]]
            if rows:
                result["excel"] = exporter.export_sentiment_data(
                    rows, filename=f"负面舆情日报_{date_tag}.xlsx"
                )
            else:
                result["excel"] = self._empty_note("excel")
        except Exception as e:
            result["excel"] = f"生成失败: {e}"

        # Word 摘要
        try:
            from export_manager import WordExporter
            word = WordExporter(str(self.output_dir))
            result["word"] = word.export_sentiment_report(
                self._build_word_payload(data), filename=f"负面舆情日报_{date_tag}"
            )
        except Exception as e:
            result["word"] = f"生成失败: {e}"

        # 图表
        if with_charts and data["items"]:
            try:
                from export_manager import ChartGenerator
                charts = ChartGenerator(str(self.output_dir / "charts"))
                for chart in (
                    charts.generate_sentiment_pie(data["stats"]["severity"]),
                    charts.generate_platform_bar(data["stats"]["platform"]),
                ):
                    if chart:
                        result["charts"].append(chart)
            except Exception:
                pass

        return result

    @staticmethod
    def _flatten(row: Dict) -> Dict:
        """展平行字段供 Excel 导出"""
        return {
            "监控对象": row.get("monitor_name") or "",
            "平台": row.get("platform") or "",
            "标题": row.get("title") or "",
            "链接": row.get("url") or "",
            "严重度": row.get("severity") or "",
            "情感得分": row.get("sentiment_score"),
            "发布时间": row.get("publish_time") or "",
            "发现时间": row.get("created_at") or "",
            "状态": row.get("status") or "",
        }

    @staticmethod
    def _build_word_payload(data: Dict) -> Dict:
        """构造 Word 报告数据结构（对齐 export_sentiment_report 的入参约定）"""
        stats = data["stats"]
        lines = []
        for r in data["items"][:50]:
            lines.append(
                f"[{r.get('severity', '')}] {r.get('platform', '')} | "
                f"{r.get('title', '')}  {r.get('url', '')}"
            )
        return {
            "title": f"负面舆情日报（近{data['window_days']}天）",
            "generated_at": data["generated_at"],
            "summary": (
                f"共发现负面舆情 {stats['total']} 条："
                f"紧急 {stats['severity'].get('urgent', 0)} 条、"
                f"严重 {stats['severity'].get('serious', 0)} 条、"
                f"一般 {stats['severity'].get('normal', 0)} 条。"
            ),
            "platform_distribution": stats["platform"],
            "severity_distribution": stats["severity"],
            "items": lines,
        }

    def _empty_note(self, kind: str) -> str:
        """无数据时落一个说明文件，保证日报产物可交付"""
        note = self.output_dir / f"日报说明_{datetime.now():%Y%m%d}.txt"
        note.write_text(
            f"统计窗口内（默认近1天）没有新的负面舆情记录，无需生成{kind}明细。\n"
            f"生成时间: {datetime.now().isoformat()}\n",
            encoding="utf-8"
        )
        return str(note)

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False

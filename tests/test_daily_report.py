"""
daily_report 测试 - 数据汇总 / Excel+Word 产出 / 空数据兜底
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from database import Database
from daily_report import DailyReportGenerator


class TestDailyReport(unittest.TestCase):
    """一键日报"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = Database(os.path.join(self.tmp, "m.db"))
        mid = self.db.insert_monitor("日报公司", "company", [])
        srid = self.db.insert_scan_result(mid, "weibo", 5, 2)
        self.db.insert_negative_item(
            srid, mid, "weibo", title="日报公司被投诉欺诈",
            content="涉嫌虚假宣传", url="https://x.com/1",
            severity="urgent", sentiment_score=-0.8)
        self.db.insert_negative_item(
            srid, mid, "zhihu", title="日报公司售后差",
            content="退款难", url="https://x.com/2",
            severity="normal", sentiment_score=-0.3)
        self.db.close()
        self.gen = DailyReportGenerator(
            db_path=os.path.join(self.tmp, "m.db"),
            output_dir=os.path.join(self.tmp, "reports"))

    def tearDown(self):
        self.gen.close()

    def test_collect_stats(self):
        data = self.gen.collect_data(days=1)
        self.assertEqual(data["stats"]["total"], 2)
        self.assertEqual(data["stats"]["severity"]["urgent"], 1)
        self.assertIn("weibo", data["stats"]["platform"])

    def test_collect_monitor_filter(self):
        data = self.gen.collect_data(days=1, monitor="不存在")
        self.assertEqual(data["stats"]["total"], 0)

    def test_generate_produces_files(self):
        out = self.gen.generate(days=1, with_charts=False)
        self.assertIsNotNone(out["excel"])
        self.assertIsNotNone(out["word"])
        self.assertTrue(os.path.exists(str(out["excel"])))
        self.assertTrue(os.path.exists(str(out["word"])))
        self.assertEqual(out["stats"]["total"], 2)

    def test_generate_word_payload_shape(self):
        data = self.gen.collect_data(days=1)
        payload = DailyReportGenerator._build_word_payload(data)
        self.assertIn("日报", payload["title"])
        self.assertIn("2", payload["summary"])
        self.assertTrue(payload["items"])

    def test_flatten_fields(self):
        data = self.gen.collect_data(days=1)
        row = DailyReportGenerator._flatten(data["items"][0])
        for key in ("监控对象", "平台", "标题", "链接", "严重度"):
            self.assertIn(key, row)

    def test_empty_window_note(self):
        # days=0 表示只统计今天，今天入库的2条应计入，不抛异常
        out = self.gen.generate(days=0, with_charts=False)
        self.assertIsNotNone(out["excel"])
        self.assertEqual(out["stats"]["total"], 2)

    def test_filter_no_match_yields_note(self):
        out = self.gen.generate(days=1, monitor="不存在的监控",
                                with_charts=False)
        self.assertEqual(out["stats"]["total"], 0)
        self.assertIsNotNone(out["excel"])


if __name__ == "__main__":
    unittest.main()

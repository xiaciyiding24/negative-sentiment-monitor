"""
scan_pipeline 测试 - 目标解析 / 并行搜索 / 去重 / 入库 / 告警（不出网）
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import scan_pipeline
from scan_pipeline import ScanPipeline, resolve_data_path


def _make_negative(kw):
    return {
        "title": f"{kw}被投诉虚假宣传坑害消费者",
        "content": f"多人投诉{kw}退款困难，涉嫌欺诈",
        "url": f"https://mock.com/{kw}/a?id=1",
        "author": "网友A",
        "publish_time": "2026-09-10",
    }


def _make_positive(kw):
    return {
        "title": f"{kw}发布新款产品获好评",
        "content": f"用户对{kw}表示满意，感谢平台反馈及时",
        "url": f"https://mock.com/{kw}/b",
        "author": "网友C",
        "publish_time": "2026-09-10",
    }


class _MockCrawler:
    platform_name = "mock"

    def __init__(self, items):
        self.items = items
        self.calls = 0

    def search(self, keyword, max_results=50):
        self.calls += 1
        return [
            dict(it, title=it["title"].replace("{kw}", keyword),
                 url=it["url"].replace("{kw}", keyword))
            for it in self.items[:max_results]
        ]


class TestScanPipeline(unittest.TestCase):
    """扫描编排管线"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.tmp, "data"))
        # 直接使用包内情感词典
        self.dict_path = (Path(scan_pipeline.__file__).parent.parent
                          / "data" / "sentiment_dict.json")
        self._data_dir_patcher = mock.patch.object(
            scan_pipeline, "DATA_DIR", Path(self.tmp))
        self._data_dir_patcher.start()
        self.pipeline = ScanPipeline(
            db_path=os.path.join(self.tmp, "m.db"),
            dict_path=str(self.dict_path),
            use_cache=True)
        self.neg = _MockCrawler([_make_negative("{kw}"),
                                 _make_positive("{kw}")])

    def tearDown(self):
        self._data_dir_patcher.stop()
        self.pipeline.close()

    def _install_mock(self):
        self.pipeline.engine.crawlers = {"mockp": self.neg}

    def test_run_scan_basic(self):
        self._install_mock()
        s = self.pipeline.run_scan(keywords=["测试品牌"],
                                   platforms=["mockp"], alert=False)
        self.assertEqual(s["platforms_scanned"], 1)
        self.assertEqual(s["total_results"], 2)
        self.assertEqual(s["negative_count"], 1)
        self.assertEqual(s["severity_count"]["serious"], 1)

    def test_positive_not_stored(self):
        self._install_mock()
        self.pipeline.run_scan(keywords=["品牌"], platforms=["mockp"],
                               alert=False)
        for n in self.pipeline.get_negatives():
            self.assertIn("投诉", n["title"])

    def test_cross_scan_dedup(self):
        self._install_mock()
        s1 = self.pipeline.run_scan(keywords=["品牌"], platforms=["mockp"],
                                    alert=False)
        s2 = self.pipeline.run_scan(keywords=["品牌"], platforms=["mockp"],
                                    alert=False)
        self.assertGreater(s1["total_results"], 0)
        self.assertEqual(s2["negative_count"], 0, "库内指纹应挡住重复负面")

    def test_cache_hit(self):
        self._install_mock()
        self.pipeline.run_scan(keywords=["品牌"], platforms=["mockp"],
                               alert=False)
        s2 = self.pipeline.run_scan(keywords=["品牌"], platforms=["mockp"],
                                    alert=False)
        self.assertEqual(s2["platform_stats"]["mockp"]["cached"], 1)
        self.assertEqual(self.neg.calls, 1, "第二次应走缓存不再出网")

    def test_monitor_upsert_and_linkage(self):
        self._install_mock()
        self.pipeline.run_scan(keywords=["品牌"], platforms=["mockp"],
                               alert=False)
        rows = self.pipeline.get_negatives()
        self.assertEqual(rows[0]["monitor_name"], "临时关键词")

    def test_resolve_targets_from_keywords(self):
        targets = self.pipeline.resolve_targets(keywords=["a", "b"])
        self.assertEqual(targets[0]["keywords"], ["a", "b"])

    def test_resolve_targets_monitor_not_found(self):
        with self.assertRaises(ValueError):
            self.pipeline.resolve_targets(monitor_name="不存在的监控")

    def test_resolve_targets_by_monitor_name(self):
        self.pipeline.config_manager.add_monitor(
            name="配置公司", type="company", keywords=["配置公司", "配置"])
        targets = self.pipeline.resolve_targets(monitor_name="配置公司")
        self.assertEqual(targets[0]["key"], "配置公司")
        self.assertIn("配置", targets[0]["keywords"])

    def test_no_targets_error(self):
        s = self.pipeline.run_scan(alert=False)
        self.assertIn("error", s)

    def test_search_one_platform_unknown(self):
        r = self.pipeline._search_one_platform("no_such", "词", 10, False)
        self.assertTrue(r["error"].startswith("未知平台"))

    def test_platform_error_recorded(self):
        class _Bad:
            platform_name = "bad"

            def search(self, kw, n=50):
                raise RuntimeError("模拟网络故障")

        self.pipeline.engine.crawlers = {"bad": _Bad()}
        s = self.pipeline.run_scan(keywords=["词"], platforms=["bad"],
                                   alert=False)
        self.assertIn("bad", s["errors"])

    def test_alert_triggered_for_serious(self):
        self._install_mock()
        with mock.patch.object(self.pipeline, "_send_alerts") as mock_alert:
            self.pipeline.run_scan(keywords=["品牌"], platforms=["mockp"],
                                   alert=True)
            mock_alert.assert_called_once()

    def test_no_alert_without_negatives(self):
        class _Pos:
            platform_name = "pos"

            def search(self, kw, n=50):
                return [_make_positive(kw)]

        self.pipeline.engine.crawlers = {"pos": _Pos()}
        with mock.patch.object(self.pipeline, "_send_alerts") as mock_alert:
            s = self.pipeline.run_scan(keywords=["品牌"], platforms=["pos"],
                                       alert=True)
            mock_alert.assert_not_called()
            self.assertEqual(s["negative_count"], 0)

    def test_get_negatives_filters(self):
        self._install_mock()
        self.pipeline.run_scan(keywords=["品牌"], platforms=["mockp"],
                               alert=False)
        self.assertEqual(len(self.pipeline.get_negatives(severity="serious")), 1)
        self.assertEqual(len(self.pipeline.get_negatives(severity="urgent")), 0)


class TestResolveDataPath(unittest.TestCase):
    """数据路径锚定"""

    def test_relative_anchor_to_skill_root(self):
        p = resolve_data_path("data/monitor.db")
        self.assertTrue(Path(p).is_absolute())
        self.assertIn("negative-sentiment-monitor", p)

    def test_absolute_passthrough(self):
        base = str(Path(self.tmpdir()) / "x.db")
        self.assertEqual(resolve_data_path(base), base)

    @staticmethod
    def tmpdir():
        import tempfile
        return tempfile.mkdtemp()


if __name__ == "__main__":
    unittest.main()

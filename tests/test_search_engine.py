"""
search_engine 测试 - 爬虫实例化 / 分类搜索 / 并行搜索 / capability 披露
"""
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from search_engine import SearchEngine

PLATFORM_CATEGORIES = SearchEngine.PLATFORM_CATEGORIES


class _MockCrawler:
    platform_name = "mock"

    def __init__(self, items=None, fail=False):
        self.items = items or []
        self.fail = fail

    def search(self, keyword, max_results=50):
        if self.fail:
            raise RuntimeError("模拟故障")
        return self.items[:max_results]


class TestSearchEngine(unittest.TestCase):
    """统一搜索引擎"""

    def setUp(self):
        self.engine = SearchEngine({})

    def test_all_crawlers_instantiated(self):
        # v3.0: 45+ 平台（权威媒体24 + 论坛10 + 社交5 + AI3 + live4）
        self.assertGreaterEqual(len(self.engine.crawlers), 40)

    def test_platform_categories_covered(self):
        all_platforms = set()
        for platforms in PLATFORM_CATEGORIES.values():
            all_platforms.update(platforms)
        for p in all_platforms:
            self.assertIn(p, self.engine.crawlers, f"分类平台 {p} 缺少爬虫")

    def test_live_channels_active(self):
        caps = self.engine.get_capabilities()
        for name in ("wechat", "eastmoney", "baidu_news", "sina_finance"):
            self.assertEqual(caps[name]["mode"], "live", f"{name} 应为 live 通道")

    def test_degraded_disclosed(self):
        caps = self.engine.get_capabilities()
        self.assertEqual(caps["xinhua"]["mode"], "degraded")

    def test_search_all_aggregates(self):
        self.engine.crawlers = {
            "p1": _MockCrawler([{"title": "t1"}]),
            "p2": _MockCrawler([{"title": "t2"}]),
        }
        results = self.engine.search_all("词")
        self.assertEqual(results["p1"], [{"title": "t1"}])
        self.assertEqual(results["p2"], [{"title": "t2"}])

    def test_search_all_swallows_errors(self):
        self.engine.crawlers = {
            "bad": _MockCrawler(fail=True),
            "good": _MockCrawler([{"title": "ok"}]),
        }
        results = self.engine.search_all("词")
        self.assertEqual(results["bad"], [])
        self.assertEqual(results["good"], [{"title": "ok"}])

    def test_search_platforms_subset(self):
        self.engine.crawlers = {
            "p1": _MockCrawler([{"title": "t1"}]),
            "p2": _MockCrawler([{"title": "t2"}]),
            "p3": _MockCrawler([{"title": "t3"}]),
        }
        results = self.engine.search_platforms("词", ["p1", "p3"])
        self.assertEqual(set(results.keys()), {"p1", "p3"})

    def test_search_by_category(self):
        self.engine.crawlers = {
            name: _MockCrawler([{"title": f"{name}-t"}])
            for name in PLATFORM_CATEGORIES["finance"]
        }
        results = self.engine.search_by_category("词", "finance")
        self.assertEqual(set(results.keys()),
                         set(PLATFORM_CATEGORIES["finance"]))

    def test_get_capabilities_shape(self):
        caps = self.engine.get_capabilities()
        for name, cap in caps.items():
            self.assertIn(cap["mode"], ("live", "degraded"))
            self.assertIn("note", cap)


if __name__ == "__main__":
    unittest.main()

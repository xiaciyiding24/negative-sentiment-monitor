"""
cache_manager 测试 - TTL 缓存 / URL 指纹归一化 / 结果去重 / 容量淘汰
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from cache_manager import CacheManager, url_fingerprint, DEFAULT_TTL_SECONDS


class TestUrlFingerprint(unittest.TestCase):
    """URL 指纹归一化"""

    def test_same_url_same_fingerprint(self):
        self.assertEqual(url_fingerprint("https://x.com/a"),
                         url_fingerprint("https://x.com/a"))

    def test_host_case_insensitive(self):
        self.assertEqual(url_fingerprint("https://Example.com/a"),
                         url_fingerprint("https://example.com/a"))

    def test_fragment_ignored(self):
        self.assertEqual(url_fingerprint("https://x.com/a#top"),
                         url_fingerprint("https://x.com/a"))

    def test_tracking_params_stripped(self):
        self.assertEqual(
            url_fingerprint("https://x.com/a?id=1&utm_source=t&spm=x"),
            url_fingerprint("https://x.com/a?id=1"))

    def test_trailing_slash_folded(self):
        self.assertEqual(url_fingerprint("https://x.com/a/"),
                         url_fingerprint("https://x.com/a"))

    def test_query_slash_folded(self):
        self.assertEqual(url_fingerprint("https://x.com/a/?id=1"),
                         url_fingerprint("https://x.com/a?id=1"))

    def test_different_path_different(self):
        self.assertNotEqual(url_fingerprint("https://x.com/a"),
                            url_fingerprint("https://x.com/b"))

    def test_empty_url(self):
        fp = url_fingerprint("")
        self.assertEqual(len(fp), 32)


class TestCacheManager(unittest.TestCase):
    """TTL 缓存"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "cache.json")

    def test_set_get_roundtrip(self):
        c = CacheManager(cache_path=self.path)
        c.set("weibo", "阿里巴巴", [{"url": "https://x.com/1"}])
        got = c.get("weibo", "阿里巴巴")
        self.assertEqual(got, [{"url": "https://x.com/1"}])

    def test_miss_returns_none(self):
        c = CacheManager(cache_path=self.path)
        self.assertIsNone(c.get("weibo", "不存在的词"))

    def test_keyword_normalized(self):
        c = CacheManager(cache_path=self.path)
        c.set("weibo", "ALi BaBa", [{"url": "x"}])
        self.assertIsNotNone(c.get("weibo", "alibaba"))

    def test_expired_entry_evicted_on_get(self):
        c = CacheManager(cache_path=self.path, default_ttl=9999)
        c.set("weibo", "词", [{"url": "x"}])
        key = CacheManager.make_key("weibo", "词")
        c._cache[key]["cached_at"] = "2020-01-01T00:00:00"
        self.assertIsNone(c.get("weibo", "词"))
        self.assertNotIn(key, c._cache)

    def test_persist_and_reload(self):
        c = CacheManager(cache_path=self.path)
        c.set("zhihu", "测试", [{"url": "https://x.com/2"}])
        c2 = CacheManager(cache_path=self.path)
        self.assertEqual(c2.get("zhihu", "测试"), [{"url": "https://x.com/2"}])

    def test_corrupt_file_treated_empty(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{broken json")
        c = CacheManager(cache_path=self.path)
        self.assertEqual(c._cache, {})

    def test_cleanup_returns_count(self):
        c = CacheManager(cache_path=self.path)
        c.set("a", "词", [])
        key = CacheManager.make_key("a", "词")
        c._cache[key]["cached_at"] = "2020-01-01T00:00:00"
        self.assertEqual(c.cleanup(), 1)

    def test_max_entries_eviction(self):
        c = CacheManager(cache_path=self.path, max_entries=3, default_ttl=9999)
        for i in range(5):
            c.set("p", f"词{i}", [])
            # 错开 cached_at 保证排序
            c._cache[CacheManager.make_key("p", f"词{i}")]["cached_at"] = (
                datetime.now() - timedelta(seconds=100 - i)).isoformat()
        c._evict_if_needed()
        self.assertLessEqual(len(c._cache), 3)

    def test_clear(self):
        c = CacheManager(cache_path=self.path)
        c.set("p", "词", [])
        c.clear()
        self.assertEqual(c._cache, {})

    def test_stats(self):
        c = CacheManager(cache_path=self.path)
        c.set("p", "词", [])
        s = c.stats()
        self.assertEqual(s["entries"], 1)
        self.assertEqual(s["default_ttl"], DEFAULT_TTL_SECONDS)

    def test_dedup_results_in_batch(self):
        c = CacheManager(cache_path=self.path)
        results = [
            {"url": "https://x.com/1"},
            {"url": "https://x.com/1?utm_source=t"},
            {"url": "https://x.com/2"},
        ]
        out, fps = c.dedup_results(results)
        self.assertEqual(len(out), 2)
        self.assertEqual(len(fps), 2)
        self.assertIn("url_fingerprint", out[0])

    def test_dedup_results_across_periods(self):
        c = CacheManager(cache_path=self.path)
        seen = {}
        results = [{"url": "https://x.com/1"}]
        out1, _ = c.dedup_results(results, seen)
        self.assertEqual(len(out1), 1)
        out2, _ = c.dedup_results(results, seen)
        self.assertEqual(len(out2), 0)


if __name__ == "__main__":
    unittest.main()

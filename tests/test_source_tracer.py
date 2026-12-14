"""
source_tracer 测试 - 来源识别 / 传播追踪 / 交叉核实
"""
import unittest
import os
import tempfile
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from source_tracer import SourceIdentifier, OriginTracer, ContentVerifier


class TestSourceIdentifier(unittest.TestCase):
    """来源媒体识别"""

    def setUp(self):
        self.identifier = SourceIdentifier()

    def test_identify_source_from_baodao(self):
        content = "据新华社报道，该公司经营正常，不存在破产传闻。"
        result = self.identifier.identify_source(content, "某公司经营正常")
        self.assertIsNotNone(result)
        self.assertEqual(result.get("source_name"), "新华社")
        self.assertGreater(result.get("credibility", 0), 0.7)

    def test_identify_source_from_laiyuan(self):
        content = "来源：第一财经 记者报道，该公司营收增长15%。"
        result = self.identifier.identify_source(content, "某公司营收")
        self.assertIsNotNone(result)
        self.assertEqual(result.get("source_name"), "第一财经")

    def test_identify_source_from_zhuanzi(self):
        content = "转自21世纪经济报道，该公司已获得新一轮融资。"
        result = self.identifier.identify_source(content, "某公司融资")
        self.assertIsNotNone(result)
        self.assertEqual(result.get("source_name"), "21世纪经济报道")

    def test_identify_unknown_source(self):
        content = "该公司据说要倒闭了。"
        result = self.identifier.identify_source(content, "某公司倒闭")
        # Should return low credibility for unknown source
        self.assertIsNotNone(result)
        self.assertLess(result.get("credibility", 1), 0.5)

    def test_credibility_authoritative_media(self):
        score = self.identifier.get_source_credibility("新华社")
        self.assertGreaterEqual(score, 0.85)

    def test_credibility_financial_media(self):
        score = self.identifier.get_source_credibility("东方财富")
        # 东方财富 is a financial platform, credibility should be moderate
        self.assertGreater(score, 0.2)

    def test_credibility_unknown(self):
        score = self.identifier.get_source_credibility("某某小报")
        self.assertLessEqual(score, 0.6)


class TestOriginTracer(unittest.TestCase):
    """传播路径追踪"""

    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        self.tracer = OriginTracer(db_path=self.db_path)

    def tearDown(self):
        os.close(self.db_fd)
        os.unlink(self.db_path)

    def test_register_and_trace_first_content(self):
        self.tracer.register_content(
            "http://example.com/1", "标题1", "内容A",
            "xinhua", "记者A", "2026-09-14T10:00:00")
        result = self.tracer.trace_origin(
            "http://example.com/1", "标题1", "内容A", "xinhua")
        self.assertIsNotNone(result)
        # First registered content should be identified as original
        self.assertTrue(result.get("is_original", False))

    def test_trace_repost_detection(self):
        # Register original first
        self.tracer.register_content(
            "http://example.com/1", "标题1", "相同内容A",
            "xinhua", "记者A", "2026-09-14T10:00:00")
        # Register repost (different platform, later time)
        self.tracer.register_content(
            "http://weibo.com/1", "标题1", "相同内容A",
            "weibo", "用户B", "2026-09-14T12:00:00")
        result = self.tracer.trace_origin(
            "http://weibo.com/1", "标题1", "相同内容A", "weibo")
        self.assertIsNotNone(result)
        self.assertFalse(result.get("is_original", True))

    def test_spread_chain_retrieval(self):
        self.tracer.register_content(
            "http://example.com/1", "标题", "内容",
            "xinhua", "记者", "2026-09-14T10:00:00")
        chain = self.tracer.get_spread_chain("标题内容")
        self.assertIsInstance(chain, list)


class TestContentVerifier(unittest.TestCase):
    """交叉核实验证"""

    def setUp(self):
        self.verifier = ContentVerifier()

    def test_cross_verify_consistent_sources(self):
        results = [
            {"title": "公司A营收100亿", "content": "公司A今年营收达到100亿元", "platform": "xinhua"},
            {"title": "公司A营收100亿", "content": "公司A今年营收突破100亿", "platform": "people"},
        ]
        verification = self.verifier.cross_verify(results)
        self.assertIn("agreement_score", verification)
        self.assertIn("source_count", verification)
        self.assertGreaterEqual(verification["source_count"], 2)

    def test_cross_verify_contradicting_sources(self):
        results = [
            {"title": "公司A破产", "content": "公司A已经破产倒闭", "platform": "weibo"},
            {"title": "公司A正常", "content": "公司A经营正常，盈利增长", "platform": "xinhua"},
        ]
        verification = self.verifier.cross_verify(results)
        self.assertIn("contradicting_sources", verification)

    def test_cross_verify_single_source(self):
        results = [
            {"title": "某帖", "content": "公司要倒闭了", "platform": "tieba"},
        ]
        verification = self.verifier.cross_verify(results)
        self.assertEqual(verification["source_count"], 1)

    def test_truth_probability_authoritative(self):
        results = [
            {"title": "官方确认", "content": "公司A经营正常", "platform": "xinhua"},
            {"title": "权威报道", "content": "公司A业绩增长", "platform": "people"},
        ]
        prob = self.verifier.calculate_truth_probability(results)
        # Probability should be positive for authoritative sources
        self.assertGreater(prob, 0.0)
        self.assertLessEqual(prob, 1.0)

    def test_truth_probability_empty(self):
        prob = self.verifier.calculate_truth_probability([])
        self.assertEqual(prob, 0.0)


if __name__ == "__main__":
    unittest.main()

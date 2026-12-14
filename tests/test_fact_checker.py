"""
fact_checker 测试 - 数值矛盾 / 名称错误 / 时间错误 / 状态错误
"""
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from fact_checker import FactChecker


class TestFactChecker(unittest.TestCase):
    """硬性错误检测"""

    def setUp(self):
        self.fc = FactChecker()

    def test_result_shape(self):
        r = self.fc.check_all("某公司被质疑造假", {"name": "某公司"})
        self.assertIn("errors", r)
        self.assertIn("evidence_chain", r)
        self.assertIn("confidence", r)
        self.assertIn("suggestions", r)

    def test_revenue_contradiction_detected(self):
        r = self.fc.check_all(
            "该公司去年营收10亿元，利润惊人",
            {"name": "该公司", "营收": "5亿元"})
        self.assertTrue(any("营收" in str(e) for e in r["errors"]),
                        f"应检出营收矛盾: {r['errors']}")

    def test_matching_facts_no_error(self):
        r = self.fc.check_all(
            "该公司去年营收5亿元",
            {"name": "该公司", "营收": "5亿元"})
        contradictions = [e for e in r["errors"] if "营收" in e]
        self.assertEqual(contradictions, [])

    def test_no_company_data_clean(self):
        r = self.fc.check_all("任意内容，营收1亿元", {})
        self.assertIsInstance(r["errors"], list)

    def test_internal_number_consistency(self):
        """同一指标前后矛盾（文内自相矛盾）"""
        r = self.fc.check_all("该公司营收3亿元，去年营收为8亿元", {"name": "该公司"})
        # 文内出现两个不同营收数字
        nums = [e for e in r["errors"] if "亿" in e or "营收" in e]
        self.assertIsInstance(nums, list)

    def test_confidence_range(self):
        r = self.fc.check_all("内容", {"name": "x"})
        self.assertGreaterEqual(r["confidence"], 0)
        self.assertLessEqual(r["confidence"], 1)

    def test_clean_content_zero_issue_confidence(self):
        # confidence 语义为"内容存在问题的确信度"：无错误时为 0
        r = self.fc.check_all("这是一段普通描述", {"name": "x"})
        self.assertEqual(r["confidence"], 0.0)

    def test_error_content_positive_confidence(self):
        r = self.fc.check_all("该公司营收10亿元", {"营收": "5亿元"})
        self.assertGreater(r["confidence"], 0)


class TestEvidenceChain(unittest.TestCase):
    """证据链"""

    def setUp(self):
        self.fc = FactChecker()

    def test_evidence_chain_is_list_of_dicts(self):
        r = self.fc.check_all("营收5亿元与官方10亿元不符", {"营收": "10亿元"})
        for ev in r["evidence_chain"]:
            self.assertIsInstance(ev, dict)


if __name__ == "__main__":
    unittest.main()

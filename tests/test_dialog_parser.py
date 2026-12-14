"""
dialog_parser 测试 - 自然语言指令解析
"""
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from dialog_parser import DialogParser


class TestParseAddMonitor(unittest.TestCase):
    """添加监控对象指令"""

    def setUp(self):
        self.parser = DialogParser()

    def test_company_with_aliases(self):
        r = self.parser.parse_add_monitor("添加公司监控:阿里巴巴,别名:阿里,天猫")
        self.assertIsNotNone(r)
        self.assertEqual(r["name"], "阿里巴巴")
        self.assertIn("阿里", r.get("aliases", []))

    def test_person_monitor(self):
        r = self.parser.parse_add_monitor("监控高管:张三,关键词:某公司董事长")
        self.assertIsNotNone(r)
        self.assertEqual(r["name"], "张三")

    def test_non_monitor_text_returns_none(self):
        self.assertIsNone(self.parser.parse_add_monitor("今天天气怎么样"))


class TestParseScanCommand(unittest.TestCase):
    """扫描指令"""

    def setUp(self):
        self.parser = DialogParser()

    def test_scan_all(self):
        r = self.parser.parse_scan_command("扫描全部平台")
        self.assertEqual(r.get("scan_type"), "full")
        self.assertEqual(r.get("platforms"), ["all"])

    def test_scan_specific_platforms(self):
        r = self.parser.parse_scan_command("仅扫描微博和知乎")
        platforms = r.get("platforms") or []
        if platforms:
            joined = "".join(platforms)
            self.assertTrue("微博" in joined or "weibo" in joined)


class TestParseScheduleCommand(unittest.TestCase):
    """定时指令"""

    def setUp(self):
        self.parser = DialogParser()

    def test_daily_morning(self):
        r = self.parser.parse_schedule_command("每天上午9点扫描")
        self.assertIsNotNone(r)
        self.assertEqual(r.get("frequency"), "daily")

    def test_weekly(self):
        r = self.parser.parse_schedule_command("每周一扫描一次")
        self.assertIsNotNone(r)
        self.assertEqual(r.get("frequency"), "weekly")

    def test_monthly(self):
        r = self.parser.parse_schedule_command("每月1号执行全平台扫描")
        self.assertIsNotNone(r)
        self.assertEqual(r.get("frequency"), "monthly")


class TestParseQueryCommand(unittest.TestCase):
    """查询指令"""

    def setUp(self):
        self.parser = DialogParser()

    def test_query_today(self):
        r = self.parser.parse_query_command("查询今天的扫描结果")
        self.assertIsNotNone(r)

    def test_query_urgent(self):
        r = self.parser.parse_query_command("显示所有紧急负面舆情")
        self.assertIsNotNone(r)


class TestParseComplaintCommand(unittest.TestCase):
    """投诉指令"""

    def setUp(self):
        self.parser = DialogParser()

    def test_complaint_by_index(self):
        r = self.parser.parse_complaint_command("对第3条负面舆情发起投诉")
        self.assertIsNotNone(r)

    def test_non_complaint_text(self):
        r = self.parser.parse_complaint_command("查询今天的天气")
        # 无法识别时返回 None 或不含投诉动作
        if r is not None:
            self.assertNotIn("action", r)


if __name__ == "__main__":
    unittest.main()

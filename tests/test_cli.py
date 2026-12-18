"""
cli 测试 - 命令分发与参数处理（scan 走 mock 爬虫，不出网）
"""
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import cli
import scan_pipeline


class CLITestBase(unittest.TestCase):
    """隔离数据目录的基类"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.tmp, "data"))
        self._patcher = mock.patch.object(scan_pipeline, "DATA_DIR",
                                          Path(self.tmp))
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()


class TestMonitorCommands(CLITestBase):
    """monitor 子命令"""

    def _run(self, argv):
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            code = cli.main(argv)
        return code, buf.getvalue()

    def test_monitor_add_and_list(self):
        code, out = self._run([
            "monitor", "add", "--name", "CLI测试公司",
            "--keywords", "CLI测试,子品牌", "--aliases", "别名A"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertTrue(data["ok"])

        code, out = self._run(["monitor", "list"])
        data = json.loads(out)
        self.assertEqual(data["count"], 1)
        self.assertIn("子品牌", data["monitors"][0]["keywords"])

    def test_monitor_remove(self):
        _, out = self._run(["monitor", "add", "--name", "待删"])
        mid = json.loads(out)["monitor"]["id"]
        code, out = self._run(["monitor", "remove", "--monitor-id", mid])
        self.assertTrue(json.loads(out)["ok"])
        _, out = self._run(["monitor", "list"])
        self.assertEqual(json.loads(out)["count"], 0)

    def test_monitor_add_requires_name(self):
        code, _ = self._run(["monitor", "add", "--keywords", "x"])
        data = json.loads(_)
        self.assertIn("ok", data)  # name 缺省时不应崩溃


class TestScanCommand(CLITestBase):
    """scan 子命令（mock 爬虫）"""

    def test_scan_with_mock(self):
        import scan_pipeline as sp
        with mock.patch.object(sp.ScanPipeline, "run_scan") as mock_scan:
            mock_scan.return_value = {
                "total_results": 3, "negative_count": 1,
                "platforms_scanned": 2}
            buf = io.StringIO()
            with mock.patch("sys.stdout", buf):
                code = cli.main(["scan", "--keywords", "品牌",
                                 "--platforms", "weibo,zhihu"])
        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["total_results"], 3)
        args, kwargs = mock_scan.call_args
        self.assertEqual(kwargs["keywords"], ["品牌"])
        self.assertEqual(kwargs["platforms"], ["weibo", "zhihu"])

    def test_negatives_empty(self):
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            code = cli.main(["negatives"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(buf.getvalue())["count"], 0)


class TestStatusCommand(CLITestBase):
    """status 子命令"""

    def test_status_outputs(self):
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            code = cli.main(["status"])
        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["version"], "3.0.0")
        self.assertTrue(data["database_ready"])
        self.assertIn("platform_capabilities", data)
        self.assertEqual(data["platform_capabilities"]["wechat"]["mode"],
                         "live")


class TestScheduleCommand(CLITestBase):
    """schedule 子命令"""

    def test_schedule_set_and_list(self):
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            code = cli.main(["schedule", "set", "--name", "每日扫描",
                             "--freq", "daily", "--time", "09:30"])
        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertTrue(data["ok"])
        self.assertFalse(data["windows_task_installed"])

        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            cli.main(["schedule", "list"])
        data = json.loads(buf.getvalue())
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["tasks"][0]["time"], "09:30")


class TestInitCommand(CLITestBase):
    """init 子命令"""

    def test_init_creates_dirs(self):
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            code = cli.main(["init"])
        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertTrue(data["ok"])

    def test_no_command_prints_help(self):
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            code = cli.main([])
        self.assertEqual(code, 1)


class TestComplainCommand(CLITestBase):
    """complain 子命令（mock 策略引擎）"""

    def test_complain_missing_item(self):
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            code = cli.main(["complain", "999"])
        data = json.loads(buf.getvalue())
        self.assertIn("error", data)

    def test_complain_with_mock_engine(self):
        # 先造一条负面入库
        from database import Database
        db = Database(os.path.join(self.tmp, "monitor.db"))
        mid = db.insert_monitor("公司", "company", [])
        srid = db.insert_scan_result(mid, "weibo", 1, 1)
        item_id = db.insert_negative_item(
            srid, mid, "weibo", title="负面标题", content="欺诈内容",
            url="https://x.com/1")
        db.close()

        fake_plan = {"primary_plan": {"channel": "cac"},
                     "estimated_success_rate": 0.8}
        with mock.patch("complaint_strategy.ComplaintStrategyEngine."
                        "analyze_and_generate", return_value=fake_plan):
            buf = io.StringIO()
            with mock.patch("sys.stdout", buf):
                code = cli.main(["complain", str(item_id)])
        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["negative_item_id"], item_id)
        self.assertEqual(data["estimated_success_rate"], 0.8)


if __name__ == "__main__":
    unittest.main()

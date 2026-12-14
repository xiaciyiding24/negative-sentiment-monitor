"""
scheduler 测试 - 任务增删 / webhook 通知 / SMTP 邮件（均 mock 网络）
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from scheduler import Scheduler


class TestSchedulerTasks(unittest.TestCase):
    """定时任务管理"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.sch = Scheduler(os.path.join(self.tmp, "schedule.json"))

    def test_add_task(self):
        task = self.sch.add_task("每日扫描", "daily", "09:00")
        self.assertEqual(task["frequency"], "daily")
        self.assertEqual(task["time"], "09:00")
        self.assertIsNotNone(task["next_run"])

    def test_task_persisted(self):
        task = self.sch.add_task("每周扫描", "weekly", "10:00", day=0)
        sch2 = Scheduler(os.path.join(self.tmp, "schedule.json"))
        tasks = sch2.get_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["name"], "每周扫描")

    def test_disable_enable(self):
        task = self.sch.add_task("任务", "daily")
        self.assertTrue(self.sch.disable_task(task["id"]))
        self.assertEqual(len(self.sch.get_tasks(enabled_only=True)), 0)
        self.assertTrue(self.sch.enable_task(task["id"]))
        self.assertEqual(len(self.sch.get_tasks(enabled_only=True)), 1)

    def test_remove_task(self):
        task = self.sch.add_task("任务", "daily")
        self.assertTrue(self.sch.remove_task(task["id"]))
        self.assertEqual(self.sch.get_tasks(), [])

    def test_frequency_validation(self):
        with self.assertRaises(ValueError):
            self.sch.add_task("非法频率", "hourly")


class TestWebhookNotification(unittest.TestCase):
    """webhook 通知"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.sch = Scheduler(os.path.join(self.tmp, "schedule.json"))
        self.sch.enable_notification(webhook_url="https://hooks.example/xyz")

    def test_disabled_notification_returns_false(self):
        self.sch.disable_notification()
        self.assertFalse(self.sch.send_notification("标题", "内容"))

    def test_webhook_success(self):
        resp = mock.Mock(status_code=200)
        with mock.patch("requests.post", return_value=resp) as mp:
            self.assertTrue(self.sch.send_notification("标题", "内容"))
            mp.assert_called_once()
            payload = mp.call_args.kwargs["json"]
            self.assertEqual(payload["msgtype"], "markdown")
            self.assertIn("标题", payload["markdown"]["title"])

    def test_webhook_non_200(self):
        resp = mock.Mock(status_code=500)
        with mock.patch("requests.post", return_value=resp):
            self.assertFalse(self.sch._send_webhook("u", "t", "c"))


class TestEmailNotification(unittest.TestCase):
    """SMTP 邮件通知"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.sch = Scheduler(os.path.join(self.tmp, "schedule.json"))

    def _enable_email(self, **overrides):
        cfg = {"to": "ops@example.com", "smtp_host": "smtp.example.com",
               "smtp_port": 465, "smtp_user": "bot@example.com",
               "smtp_password": "secret", "smtp_ssl": True}
        cfg.update(overrides)
        self.sch.config["notification"]["enabled"] = True
        self.sch.config["notification"]["email"] = cfg

    def test_missing_config_skips(self):
        self.sch.config["notification"]["enabled"] = True
        self.sch.config["notification"]["email"] = {"to": "a@x.com"}
        self.assertFalse(self.sch._send_email("t", "c"))

    def test_no_recipient_skips(self):
        self.sch.config["notification"]["enabled"] = True
        self.sch.config["notification"]["email"] = {}
        self.assertFalse(self.sch._send_email("t", "c"))

    def test_email_sent_via_ssl(self):
        self._enable_email()
        sent = {}
        server = mock.MagicMock()
        server.sendmail.side_effect = \
            lambda f, t, body: sent.update({"from": f, "to": t,
                                            "body": body})
        with mock.patch("smtplib.SMTP_SSL", return_value=server) as mp:
            self.assertTrue(self.sch._send_email("标题", "正文"))
            mp.assert_called_once()
        self.assertEqual(sent["to"], ["ops@example.com"])
        import base64
        payload = sent["body"].split("\n\n", 1)[1]
        self.assertIn("正文", base64.b64decode(payload).decode("utf-8"))
        server.quit.assert_called_once()

    def test_email_non_ssl_uses_smtp(self):
        self._enable_email(smtp_ssl=False, smtp_port=25)
        server = mock.MagicMock()
        with mock.patch("smtplib.SMTP", return_value=server) as mp:
            self.assertTrue(self.sch._send_email("t", "c"))
            mp.assert_called_once()

    def test_send_notification_both_channels(self):
        self._enable_email()
        self.sch.config["notification"]["webhook_url"] = "https://hooks.example/x"
        resp = mock.Mock(status_code=200)
        with mock.patch("requests.post", return_value=resp), \
             mock.patch("smtplib.SMTP_SSL", return_value=mock.MagicMock()):
            self.assertTrue(self.sch.send_notification("t", "c"))

    def test_email_string_config_normalized(self):
        """email 配置为纯字符串时按收件人处理并提示缺配置"""
        self.sch.config["notification"]["enabled"] = True
        self.sch.config["notification"]["email"] = "a@x.com"
        self.assertFalse(self.sch._send_email("t", "c"))


if __name__ == "__main__":
    unittest.main()

"""
calendar_sync 测试 - ICS 生成内容 / 本地日历
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from calendar_sync import IcsGenerator, LocalCalendar
from database import Database


class TestIcsGenerator(unittest.TestCase):
    """ICS 文件生成"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.gen = IcsGenerator(self.tmp)

    def _sample_events(self):
        return [{
            "title": "投诉跟进",
            "description": "对 CAC 投诉单的7天跟进",
            "start_time": "2026-09-15T09:00:00",
            "end_time": "2026-09-15T10:00:00",
        }]

    def test_generates_valid_ics(self):
        path = self.gen.generate_ics(self._sample_events(), "test.ics")
        content = Path(path).read_text(encoding="utf-8")
        self.assertIn("BEGIN:VCALENDAR", content)
        self.assertIn("END:VCALENDAR", content)
        self.assertIn("BEGIN:VEVENT", content)
        self.assertIn("END:VEVENT", content)

    def test_event_title_present(self):
        path = self.gen.generate_ics(self._sample_events(), "t2.ics")
        content = Path(path).read_text(encoding="utf-8")
        self.assertIn("投诉跟进", content)

    def test_datetime_formatted_as_basic(self):
        path = self.gen.generate_ics(self._sample_events(), "t3.ics")
        content = Path(path).read_text(encoding="utf-8")
        # ICS 基本格式 DTSTART:YYYYMMDDTHHMMSS
        self.assertIn("DTSTART:20260915T090000", content)

    def test_empty_events_still_valid(self):
        path = self.gen.generate_ics([], "empty.ics")
        content = Path(path).read_text(encoding="utf-8")
        self.assertIn("BEGIN:VCALENDAR", content)


class TestLocalCalendar(unittest.TestCase):
    """本地日历"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = Database(os.path.join(self.tmp, "cal.db"))
        self.cal = LocalCalendar(self.db)

    def tearDown(self):
        self.db.close()

    def test_add_and_query_today(self):
        from datetime import datetime
        today = datetime.now().strftime("%Y-%m-%dT09:00:00")
        self.cal.add_event("complaint_followup", "跟进任务", today)
        events = self.cal.get_today_events()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["title"], "跟进任务")

    def test_unsynced_flow(self):
        self.cal.add_event("scan", "扫描任务", "2026-09-11T10:00:00")
        unsynced = self.cal.get_unsynced_events()
        self.assertEqual(len(unsynced), 1)
        self.cal.mark_synced(unsynced[0]["id"])
        self.assertEqual(len(self.cal.get_unsynced_events()), 0)


if __name__ == "__main__":
    unittest.main()

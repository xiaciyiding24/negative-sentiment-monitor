"""
单元测试 - 数据库
"""
import unittest
import tempfile
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from database import Database


class TestDatabase(unittest.TestCase):
    """测试数据库"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.db")
        self.db = Database(self.db_path)
    
    def tearDown(self):
        """测试后清理"""
        self.db.close()
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_insert_monitor(self):
        """测试插入监控对象"""
        monitor_id = self.db.insert_monitor(
            name="测试公司",
            type="company",
            keywords=["测试", "公司"],
            aliases=["测试集团"]
        )
        
        self.assertGreater(monitor_id, 0)
    
    def test_get_monitors(self):
        """测试获取监控对象"""
        self.db.insert_monitor("公司1", "company", ["公司1"])
        self.db.insert_monitor("公司2", "company", ["公司2"])
        
        monitors = self.db.get_monitors()
        self.assertEqual(len(monitors), 2)
    
    def test_insert_scan_result(self):
        """测试插入扫描结果"""
        monitor_id = self.db.insert_monitor("测试", "company", ["测试"])
        scan_id = self.db.insert_scan_result(monitor_id, "weibo", 10, 2)
        
        self.assertGreater(scan_id, 0)
    
    def test_insert_negative_item(self):
        """测试插入负面舆情"""
        monitor_id = self.db.insert_monitor("测试", "company", ["测试"])
        scan_id = self.db.insert_scan_result(monitor_id, "weibo", 10, 2)
        
        item_id = self.db.insert_negative_item(
            scan_result_id=scan_id,
            monitor_id=monitor_id,
            platform="weibo",
            title="测试标题",
            content="测试内容",
            url="https://test.com",
            severity="serious"
        )
        
        self.assertGreater(item_id, 0)
    
    def test_get_pending_negative_items(self):
        """测试获取待处理负面舆情"""
        monitor_id = self.db.insert_monitor("测试", "company", ["测试"])
        scan_id = self.db.insert_scan_result(monitor_id, "weibo", 10, 2)
        
        self.db.insert_negative_item(
            scan_id, monitor_id, "weibo", "标题1", severity="normal"
        )
        self.db.insert_negative_item(
            scan_id, monitor_id, "weibo", "标题2", severity="serious"
        )
        
        items = self.db.get_pending_negative_items()
        self.assertEqual(len(items), 2)
    
    def test_insert_complaint(self):
        """测试插入投诉记录"""
        monitor_id = self.db.insert_monitor("测试", "company", ["测试"])
        scan_id = self.db.insert_scan_result(monitor_id, "weibo", 10, 2)
        item_id = self.db.insert_negative_item(
            scan_id, monitor_id, "weibo", "标题", severity="normal"
        )
        
        complaint_id = self.db.insert_complaint(
            item_id, "cac", "投诉文案", "auto"
        )
        
        self.assertGreater(complaint_id, 0)
    
    def test_update_complaint_status(self):
        """测试更新投诉状态"""
        monitor_id = self.db.insert_monitor("测试", "company", ["测试"])
        scan_id = self.db.insert_scan_result(monitor_id, "weibo", 10, 2)
        item_id = self.db.insert_negative_item(
            scan_id, monitor_id, "weibo", "标题", severity="normal"
        )
        complaint_id = self.db.insert_complaint(item_id, "cac", "投诉文案")
        
        self.db.update_complaint_status(complaint_id, "submitted", "TEST123")
        
        # 验证更新
        complaint = self.db.fetchone(
            "SELECT * FROM complaints WHERE id = ?", (complaint_id,)
        )
        self.assertEqual(complaint["status"], "submitted")
        self.assertEqual(complaint["complaint_number"], "TEST123")
    
    def test_insert_complaint_progress(self):
        """测试插入投诉进度"""
        monitor_id = self.db.insert_monitor("测试", "company", ["测试"])
        scan_id = self.db.insert_scan_result(monitor_id, "weibo", 10, 2)
        item_id = self.db.insert_negative_item(
            scan_id, monitor_id, "weibo", "标题", severity="normal"
        )
        complaint_id = self.db.insert_complaint(item_id, "cac", "投诉文案")
        
        self.db.insert_complaint_progress(complaint_id, "submitted", "已提交")
        
        progress = self.db.get_complaint_progress(complaint_id)
        self.assertEqual(len(progress), 1)
        self.assertEqual(progress[0]["status"], "submitted")
    
    def test_insert_calendar_event(self):
        """测试插入日历事件"""
        from datetime import datetime
        
        event_id = self.db.insert_calendar_event(
            event_type="scan",
            title="扫描事件",
            start_time=datetime.now().isoformat(),
            description="测试扫描"
        )
        
        self.assertGreater(event_id, 0)
    
    def test_get_unsynced_calendar_events(self):
        """测试获取未同步日历事件"""
        from datetime import datetime
        
        self.db.insert_calendar_event(
            "scan", "事件1", datetime.now().isoformat()
        )
        self.db.insert_calendar_event(
            "complaint", "事件2", datetime.now().isoformat()
        )
        
        events = self.db.get_unsynced_calendar_events()
        self.assertEqual(len(events), 2)


if __name__ == '__main__':
    unittest.main()

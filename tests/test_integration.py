"""
集成测试 - 端到端流程
"""
import unittest
import tempfile
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from database import Database
from config_manager import ConfigManager
from sentiment_analyzer import SentimentAnalyzer
from complaint_generator import ComplaintGenerator
from complaint_submitter import ComplaintSubmitter, ComplaintTracker


class TestIntegration(unittest.TestCase):
    """集成测试"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        
        # 初始化各模块
        self.db = Database(os.path.join(self.temp_dir, "test.db"))
        self.cm = ConfigManager(os.path.join(self.temp_dir, "monitors.json"))
        
        # 创建测试词典
        import json
        dict_path = os.path.join(self.temp_dir, "dict.json")
        with open(dict_path, 'w', encoding='utf-8') as f:
            json.dump({
                "negative_words": ["欺诈", "造假", "投诉"],
                "positive_words": ["优秀"],
                "severity_keywords": {"urgent": [], "serious": [], "normal": ["投诉"]}
            }, f, ensure_ascii=False)
        
        self.sa = SentimentAnalyzer(dict_path)
        self.cg = ComplaintGenerator(os.path.join(self.temp_dir, "templates.json"))
        self.cs = ComplaintSubmitter()
        self.ct = ComplaintTracker(self.db)
    
    def tearDown(self):
        """测试后清理"""
        self.db.close()
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_full_workflow(self):
        """测试完整工作流程"""
        # 1. 添加监控对象
        monitor = self.cm.add_monitor(
            name="测试公司",
            type="company",
            keywords=["测试公司"],
            aliases=["测试"]
        )
        self.assertIsNotNone(monitor)
        
        # 2. 模拟扫描结果
        scan_items = [
            {
                "title": "测试公司涉嫌欺诈",
                "content": "该公司涉嫌欺诈消费者",
                "url": "https://test.com/1",
                "platform": "weibo"
            },
            {
                "title": "测试公司产品优秀",
                "content": "该产品获得用户好评",
                "url": "https://test.com/2",
                "platform": "weibo"
            }
        ]
        
        # 3. 负面识别
        negative_items = self.sa.filter_negative(scan_items, ["测试公司"])
        self.assertEqual(len(negative_items), 1)
        self.assertIn("欺诈", negative_items[0]["title"])
        
        # 4. 保存到数据库
        monitor_id = self.db.insert_monitor(
            monitor["name"], monitor["type"], monitor["keywords"], monitor["aliases"]
        )
        scan_id = self.db.insert_scan_result(monitor_id, "weibo", 2, 1)
        
        item_id = self.db.insert_negative_item(
            scan_id, monitor_id, "weibo",
            negative_items[0]["title"],
            negative_items[0]["content"],
            negative_items[0]["url"],
            severity=negative_items[0]["sentiment_analysis"]["severity"]
        )
        
        # 5. 生成投诉文案
        reporter_info = {"name": "测试公司", "phone": "13800138000", "email": "test@test.com"}
        complaint_result = self.cg.generate("cac", negative_items[0], reporter_info)
        self.assertIn("text", complaint_result)
        complaint_text = complaint_result["text"]
        
        # 6. 创建投诉记录
        complaint_id = self.ct.create_complaint(item_id, "cac", complaint_text, "auto")
        self.assertGreater(complaint_id, 0)
        
        # 7. 提交投诉（mock 掉 Playwright 浏览器提交：单测不依赖浏览器二进制）
        mock_submit_result = {
            "success": True,
            "complaint_number": "CAC-TEST-0001",
            "submit_time": "2026-09-11T00:00:00",
            "error": None,
        }
        orig_submit = self.cs.submit_auto
        self.cs.submit_auto = lambda *a, **k: mock_submit_result
        try:
            result = self.cs.submit_auto("cac", complaint_text, negative_items[0], reporter_info)
        finally:
            self.cs.submit_auto = orig_submit
        self.assertTrue(result["success"])
        
        # 8. 更新投诉状态
        self.ct.submit_complaint(complaint_id, result["complaint_number"])
        
        # 9. 验证投诉进度
        progress = self.ct.get_progress(complaint_id)
        self.assertGreater(len(progress), 0)
        
        # 10. 获取统计
        stats = self.ct.get_statistics()
        self.assertEqual(stats["total"], 1)


if __name__ == '__main__':
    unittest.main()

"""
单元测试 - 存档管理模块
"""
import unittest
import tempfile
import os
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from archive_manager import ArchiveManager, ArchiveTemplates


class TestArchiveManager(unittest.TestCase):
    """测试存档管理器"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.db")
        self.archive_dir = os.path.join(self.temp_dir, "archives")
        
        self.manager = ArchiveManager(self.db_path, self.archive_dir)
        
        self.negative_item = {
            "url": "https://weibo.com/123456",
            "title": "测试公司涉嫌欺诈",
            "content": "该公司涉嫌虚假宣传和欺诈消费者",
            "platform": "weibo",
            "author": "test_user",
            "publish_time": "2026-09-11 10:00:00",
            "sentiment_category": "rumor_disinformation",
            "sentiment_severity": "serious",
            "sentiment_score": 0.85
        }
        
        self.complaint_info = {
            "target": "weibo",
            "text": "举报该内容涉嫌虚假信息",
            "category": "网络谣言",
            "channel": "微博投诉"
        }
        
        self.reporter_info = {
            "name": "测试公司",
            "phone": "13800138000"
        }
    
    def tearDown(self):
        """测试后清理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_create_archive(self):
        """测试创建存档"""
        archive_id = self.manager.create_archive(
            self.negative_item, self.complaint_info, self.reporter_info
        )
        
        self.assertIsNotNone(archive_id)
        self.assertTrue(archive_id.startswith("ARCH-"))
    
    def test_get_archive(self):
        """测试获取存档"""
        archive_id = self.manager.create_archive(
            self.negative_item, self.complaint_info, self.reporter_info
        )
        
        archive = self.manager.get_archive(archive_id)
        
        self.assertIsNotNone(archive)
        self.assertEqual(archive["original_url"], "https://weibo.com/123456")
        self.assertEqual(archive["original_title"], "测试公司涉嫌欺诈")
        self.assertEqual(archive["status"], "pending")
    
    def test_save_screenshot(self):
        """测试保存截图"""
        archive_id = self.manager.create_archive(self.negative_item)
        
        # 创建模拟截图数据
        screenshot_data = b"fake_screenshot_data"
        screenshot_path = self.manager.save_screenshot(archive_id, screenshot_data)
        
        self.assertTrue(os.path.exists(screenshot_path))
        
        # 验证数据库更新
        archive = self.manager.get_archive(archive_id)
        self.assertIsNotNone(archive["screenshot_path"])
    
    def test_update_status(self):
        """测试更新状态"""
        archive_id = self.manager.create_archive(self.negative_item)
        
        self.manager.update_status(archive_id, "submitted", "已提交投诉")
        
        archive = self.manager.get_archive(archive_id)
        self.assertEqual(archive["status"], "submitted")
        self.assertIsNotNone(archive["submit_time"])
    
    def test_record_result(self):
        """测试记录结果"""
        archive_id = self.manager.create_archive(self.negative_item)
        
        result = {
            "takedown_success": True,
            "takedown_time": "2026-09-12 10:00:00",
            "impact_assessment": "内容已删除，影响消除"
        }
        
        self.manager.record_result(archive_id, result)
        
        archive = self.manager.get_archive(archive_id)
        self.assertTrue(archive["takedown_success"])
        self.assertEqual(archive["takedown_time"], "2026-09-12 10:00:00")
    
    def test_add_lessons_learned(self):
        """测试添加复盘经验"""
        archive_id = self.manager.create_archive(self.negative_item)
        
        lessons = {
            "learned": "1. 投诉文案要精准\n2. 证据要充分",
            "problems": "处理周期较长",
            "suggestions": "建立投诉模板库"
        }
        
        self.manager.add_lessons_learned(archive_id, lessons)
        
        archive = self.manager.get_archive(archive_id)
        self.assertIn("投诉文案要精准", archive["lessons_learned"])
    
    def test_add_evidence(self):
        """测试添加证据"""
        archive_id = self.manager.create_archive(self.negative_item)
        
        self.manager.add_evidence(
            archive_id, "link",
            evidence_url="https://example.com/evidence"
        )
        
        archive = self.manager.get_archive(archive_id)
        self.assertEqual(len(archive["evidence"]), 1)
        self.assertEqual(archive["evidence"][0]["evidence_type"], "link")
    
    def test_list_archives(self):
        """测试列出存档"""
        # 创建多个存档
        self.manager.create_archive(self.negative_item)
        self.manager.create_archive(self.negative_item)
        
        archives = self.manager.list_archives()
        
        self.assertEqual(len(archives), 2)
    
    def test_search_archives(self):
        """测试搜索存档"""
        self.manager.create_archive(self.negative_item)
        
        archives = self.manager.search_archives("欺诈")
        
        self.assertEqual(len(archives), 1)
    
    def test_get_statistics(self):
        """测试获取统计"""
        # 创建不同状态的存档
        id1 = self.manager.create_archive(self.negative_item)
        id2 = self.manager.create_archive(self.negative_item)
        
        self.manager.update_status(id1, "resolved")
        self.manager.record_result(id1, {"takedown_success": True})
        
        stats = self.manager.get_statistics()
        
        self.assertEqual(stats["total"], 2)
        self.assertEqual(stats["by_status"].get("resolved", 0), 1)
        self.assertGreater(stats["success_rate"], 0)
    
    def test_generate_report(self):
        """测试生成报告"""
        archive_id = self.manager.create_archive(
            self.negative_item, self.complaint_info, self.reporter_info
        )
        
        report = self.manager.generate_report(archive_id)
        
        self.assertIn("舆情处理存档报告", report)
        self.assertIn("测试公司涉嫌欺诈", report)
        self.assertIn("https://weibo.com/123456", report)
    
    def test_export_archive(self):
        """测试导出存档"""
        archive_id = self.manager.create_archive(self.negative_item)
        
        output_path = os.path.join(self.temp_dir, "export.json")
        self.manager.export_archive(archive_id, output_path)
        
        self.assertTrue(os.path.exists(output_path))
        
        with open(output_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self.assertEqual(data["archive_id"], archive_id)
    
    def test_timeline(self):
        """测试时间线记录"""
        archive_id = self.manager.create_archive(self.negative_item)
        
        self.manager.update_status(archive_id, "submitted")
        self.manager.update_status(archive_id, "resolved")
        
        archive = self.manager.get_archive(archive_id)
        
        # 应该有3个时间线事件：created, submitted, resolved
        self.assertEqual(len(archive["timeline"]), 3)
        
        # 验证事件类型
        event_types = [e["action_type"] for e in archive["timeline"]]
        self.assertIn("created", event_types)
        self.assertIn("status_submitted", event_types)
        self.assertIn("status_resolved", event_types)


class TestArchiveTemplates(unittest.TestCase):
    """测试存档模板"""
    
    def test_generate_lessons_template_success(self):
        """测试成功案例的复盘模板"""
        archive = {
            "takedown_success": True,
            "original_platform": "weibo",
            "sentiment_category": "rumor_disinformation"
        }
        
        template = ArchiveTemplates.generate_lessons_template(archive)
        
        self.assertIn("learned", template)
        self.assertIn("problems", template)
        self.assertIn("suggestions", template)
        self.assertIn("成功", template["learned"])
    
    def test_generate_lessons_template_failure(self):
        """测试失败案例的复盘模板"""
        archive = {
            "takedown_success": False,
            "original_platform": "weibo",
            "sentiment_category": "rumor_disinformation"
        }
        
        template = ArchiveTemplates.generate_lessons_template(archive)
        
        self.assertIn("learned", template)
        self.assertIn("需改进", template["learned"])
    
    def test_generate_impact_assessment(self):
        """测试生成影响评估"""
        archive = {
            "sentiment_severity": "urgent",
            "original_platform": "weibo"
        }
        
        assessment = ArchiveTemplates.generate_impact_assessment(archive)
        
        self.assertIn("影响严重", assessment)


if __name__ == "__main__":
    unittest.main()

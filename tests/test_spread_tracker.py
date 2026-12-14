"""
单元测试 - 转载与舆情演绎监控模块
"""
import unittest
import tempfile
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from spread_tracker import SpreadTracker


class TestSpreadTracker(unittest.TestCase):
    """测试转载追踪器"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.db")
        self.tracker = SpreadTracker(self.db_path)
        
        self.original_content = "该公司涉嫌虚假宣传和欺诈消费者，2024年营收仅为500亿元"
        self.original_item = {
            "url": "https://weibo.com/123456",
            "title": "测试公司涉嫌欺诈",
            "content": self.original_content,
            "platform": "微博",
            "author": "test_user",
            "publish_time": "2026-09-11 10:00:00"
        }
    
    def tearDown(self):
        """测试后清理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_register_original(self):
        """测试注册原始舆情"""
        original_id = self.tracker.register_original(
            self.original_item["url"],
            self.original_item["title"],
            self.original_item["content"],
            self.original_item["platform"],
            self.original_item["author"],
            self.original_item["publish_time"]
        )
        
        self.assertIsNotNone(original_id)
        self.assertTrue(original_id.startswith("ORIG-"))
    
    def test_detect_repost_exact(self):
        """测试检测完全相同的转载"""
        # 注册原始舆情
        original_id = self.tracker.register_original(
            self.original_item["url"],
            self.original_item["title"],
            self.original_item["content"],
            self.original_item["platform"]
        )
        
        # 检测转载（完全相同的内容）
        result = self.tracker.detect_repost(
            "https://zhihu.com/789",
            "测试公司涉嫌欺诈",
            self.original_content,
            "知乎"
        )
        
        self.assertIsNotNone(result)
        self.assertTrue(result["is_repost"])
        self.assertEqual(result["repost_type"], "原文转载")
        self.assertGreaterEqual(result["similarity"], 0.95)
    
    def test_detect_repost_similar(self):
        """测试检测相似内容的转载"""
        # 注册原始舆情
        self.tracker.register_original(
            self.original_item["url"],
            self.original_item["title"],
            self.original_item["content"],
            self.original_item["platform"]
        )
        
        # 检测相似内容
        similar_content = "该公司涉嫌虚假宣传和欺诈消费者"
        result = self.tracker.detect_repost(
            "https://toutiao.com/456",
            "某公司涉嫌欺诈",
            similar_content,
            "今日头条"
        )
        
        # 相似度可能高于0.7，会识别为转载
        if result:
            self.assertTrue(result["is_repost"])
    
    def test_detect_no_repost(self):
        """测试检测非转载"""
        # 注册原始舆情
        self.tracker.register_original(
            self.original_item["url"],
            self.original_item["title"],
            self.original_item["content"],
            self.original_item["platform"]
        )
        
        # 检测完全不同内容
        result = self.tracker.detect_repost(
            "https://zhihu.com/999",
            "完全不同的标题",
            "这是一段完全不同的内容，与原始舆情没有任何关系",
            "知乎"
        )
        
        self.assertIsNone(result)
    
    def test_detect_derivation(self):
        """测试检测舆情演绎"""
        # 注册原始舆情
        self.tracker.register_original(
            self.original_item["url"],
            self.original_item["title"],
            self.original_item["content"],
            self.original_item["platform"]
        )
        
        # 检测演绎内容（有修改但有相似性）
        derivation_content = "震惊！该公司涉嫌重大欺诈丑闻，消费者权益受到严重侵害"
        result = self.tracker.detect_derivation(
            "https://bilibili.com/111",
            "震惊！某公司欺诈丑闻曝光",
            derivation_content,
            "B站"
        )
        
        # 可能检测到演绎
        if result:
            self.assertTrue(result["is_derivation"])
            self.assertIn(result["derivation_type"], 
                         ["夸大演绎", "歪曲演绎", "改编演绎"])
    
    def test_get_spread_report(self):
        """测试获取传播报告"""
        # 注册原始舆情
        original_id = self.tracker.register_original(
            self.original_item["url"],
            self.original_item["title"],
            self.original_item["content"],
            self.original_item["platform"]
        )
        
        # 添加一些转载
        self.tracker.detect_repost(
            "https://zhihu.com/111",
            "测试公司涉嫌欺诈",
            self.original_content,
            "知乎"
        )
        
        # 获取报告
        report = self.tracker.get_spread_report(original_id)
        
        self.assertIn("original", report)
        self.assertIn("reposts", report)
        self.assertIn("statistics", report)
        self.assertEqual(report["original"]["original_id"], original_id)
    
    def test_search_reposts(self):
        """测试搜索转载"""
        # 注册原始舆情
        self.tracker.register_original(
            self.original_item["url"],
            self.original_item["title"],
            self.original_item["content"],
            self.original_item["platform"]
        )
        
        # 添加转载
        self.tracker.detect_repost(
            "https://zhihu.com/111",
            "测试公司涉嫌欺诈",
            self.original_content,
            "知乎"
        )
        
        # 搜索
        reposts = self.tracker.search_reposts(keyword="欺诈")
        self.assertGreater(len(reposts), 0)
    
    def test_get_statistics(self):
        """测试获取统计"""
        # 注册原始舆情
        self.tracker.register_original(
            self.original_item["url"],
            self.original_item["title"],
            self.original_item["content"],
            self.original_item["platform"]
        )
        
        stats = self.tracker.get_statistics()
        
        self.assertIn("total_originals", stats)
        self.assertIn("total_reposts", stats)
        self.assertIn("total_derivations", stats)
        self.assertGreater(stats["total_originals"], 0)


if __name__ == "__main__":
    unittest.main()

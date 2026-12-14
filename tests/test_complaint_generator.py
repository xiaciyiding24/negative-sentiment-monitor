"""
测试用例 - 投诉生成器（升级版）
"""
import unittest
import tempfile
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from complaint_generator import ComplaintGenerator


class TestComplaintGenerator(unittest.TestCase):
    """测试投诉生成器"""
    
    def setUp(self):
        """测试前准备"""
        self.generator = ComplaintGenerator(
            categories_path=str(Path(__file__).parent.parent / "data" / "complaint_categories.json"),
            adapters_path=str(Path(__file__).parent.parent / "data" / "platform_adapters.json")
        )
        
        self.negative_item = {
            "title": "某公司涉嫌欺诈消费者",
            "content": "该公司产品存在严重质量问题，多次被投诉，涉嫌虚假宣传和欺诈消费者。公司营收数据造假，实际营收远低于公开披露数据。",
            "url": "https://weibo.com/123456",
            "author": "test_user",
            "publish_time": "2026-09-11 10:00:00",
            "platform": "weibo"
        }
        
        self.company_data = {
            "公司名称": "某科技有限公司",
            "营收": "100亿",
            "员工人数": "5000人"
        }
        
        self.reporter_info = {
            "name": "某科技有限公司",
            "phone": "13800138000",
            "email": "legal@example.com"
        }
    
    def test_classify_content(self):
        """测试内容分类"""
        category_id, category_info = self.generator.classify_content(
            self.negative_item["content"], self.negative_item["title"]
        )
        
        self.assertIn(category_id, ["disinformation", "defamation", "reputation_damage"])
        self.assertIn("name", category_info)
        self.assertIn("keywords", category_info)
        self.assertIn("takedown_rate", category_info)
    
    def test_classify_disinformation(self):
        """测试虚假信息分类"""
        content = "该公司产品造假，虚假宣传，欺骗消费者"
        category_id, _ = self.generator.classify_content(content)
        
        self.assertEqual(category_id, "disinformation")
    
    def test_classify_infringement(self):
        """测试侵权分类"""
        content = "该公司抄袭竞品设计，侵犯知识产权"
        category_id, _ = self.generator.classify_content(content)
        
        self.assertEqual(category_id, "infringement")
    
    def test_classify_privacy_violation(self):
        """测试隐私侵犯分类"""
        content = "曝光该公司高管个人信息，包括住址电话"
        category_id, _ = self.generator.classify_content(content)
        
        self.assertEqual(category_id, "privacy_violation")
    
    def test_detect_factual_errors(self):
        """测试硬性错误检测"""
        content = "该公司营收仅10亿，远低于其宣称的100亿，涉嫌财务造假"
        errors = self.generator.detect_factual_errors(content, self.company_data)
        
        self.assertGreater(len(errors), 0)
        self.assertIn("营收", errors[0])
    
    def test_detect_no_errors(self):
        """测试无硬性错误"""
        content = "该公司产品质量优秀，获得用户好评"
        errors = self.generator.detect_factual_errors(content, self.company_data)
        
        self.assertEqual(len(errors), 0)
    
    def test_generate_weibo(self):
        """测试生成微博投诉文案"""
        result = self.generator.generate(
            platform_id="weibo",
            negative_item=self.negative_item,
            company_data=self.company_data,
            reporter_info=self.reporter_info
        )
        
        self.assertIn("text", result)
        self.assertIn("category", result)
        self.assertIn("category_id", result)
        self.assertIn("platform", result)
        self.assertIn("length", result)
        self.assertIn("max_length", result)
        self.assertIn("within_limit", result)
        self.assertIn("legal_basis", result)
        self.assertIn("evidence", result)
        self.assertIn("errors_detected", result)
        self.assertIn("takedown_rate", result)
        self.assertIn("tips", result)
        
        self.assertGreater(len(result["text"]), 0)
        self.assertTrue(result["within_limit"])
        self.assertLessEqual(result["length"], result["max_length"])
        self.assertEqual(result["platform_id"], "weibo")
        self.assertLessEqual(result["max_length"], 500)
    
    def test_generate_zhihu(self):
        """测试生成知乎投诉文案"""
        result = self.generator.generate(
            platform_id="zhihu",
            negative_item=self.negative_item,
            company_data=self.company_data,
            reporter_info=self.reporter_info
        )
        
        self.assertIn("text", result)
        self.assertTrue(result["within_limit"])
        self.assertEqual(result["platform_id"], "zhihu")
        self.assertLessEqual(result["max_length"], 1000)
    
    def test_generate_douyin_short(self):
        """测试生成抖音精简版投诉文案（字数限制300）"""
        result = self.generator.generate(
            platform_id="douyin",
            negative_item=self.negative_item,
            company_data=self.company_data,
            reporter_info=self.reporter_info,
            use_short=True
        )
        
        self.assertIn("text", result)
        self.assertTrue(result["within_limit"])
        self.assertLessEqual(result["length"], 300)
    
    def test_generate_cac(self):
        """测试生成中央网信办投诉文案"""
        result = self.generator.generate(
            platform_id="cac",
            negative_item=self.negative_item,
            company_data=self.company_data,
            reporter_info=self.reporter_info,
            use_short=False
        )
        
        self.assertIn("text", result)
        self.assertTrue(result["within_limit"])
        self.assertEqual(result["platform_id"], "cac")
        self.assertIn("法律依据", result["text"])
    
    def test_generate_batch(self):
        """测试批量生成投诉"""
        negative_items = [
            self.negative_item,
            {
                "title": "某公司产品存在安全隐患",
                "content": "该产品多次发生安全事故，存在严重安全隐患",
                "url": "https://zhihu.com/789",
                "platform": "zhihu"
            }
        ]
        
        results = self.generator.generate_batch(
            negative_items, self.company_data, self.reporter_info
        )
        
        self.assertEqual(len(results), 2)
        self.assertIn("negative_item", results[0])
        self.assertIn("category", results[0])
        self.assertIn("complaint", results[0])
        self.assertIn("priority", results[0])
        self.assertIn("takedown_rate", results[0])
    
    def test_elimination_strategy(self):
        """测试快速消除舆情策略"""
        negative_items = [self.negative_item]
        
        strategy = self.generator.get_elimination_strategy(
            negative_items, self.company_data, self.reporter_info
        )
        
        self.assertIn("total_items", strategy)
        self.assertIn("urgent_items", strategy)
        self.assertIn("high_success_items", strategy)
        self.assertIn("recommended_order", strategy)
        self.assertIn("estimated_success_rate", strategy)
        self.assertIn("estimated_time", strategy)
        self.assertIn("action_plan", strategy)
        
        self.assertGreater(strategy["estimated_success_rate"], 0)
        self.assertGreater(len(strategy["action_plan"]), 0)
    
    def test_legal_basis_quality(self):
        """测试法律依据质量"""
        result = self.generator.generate(
            platform_id="weibo",
            negative_item=self.negative_item,
            reporter_info=self.reporter_info
        )
        
        legal_basis = result["legal_basis"]
        
        # 应该包含具体法律条款
        self.assertIn("《", legal_basis)
        self.assertIn("》", legal_basis)
    
    def test_evidence_quality(self):
        """测试证据质量"""
        result = self.generator.generate(
            platform_id="weibo",
            negative_item=self.negative_item,
            company_data=self.company_data,
            reporter_info=self.reporter_info
        )
        
        evidence = result["evidence"]
        
        # 应该包含原文链接
        self.assertIn(self.negative_item["url"], evidence)
        
        # 应该包含公司客观数据
        if self.company_data:
            for key, value in list(self.company_data.items())[:3]:
                if value:
                    self.assertIn(str(value), evidence)


if __name__ == '__main__':
    unittest.main()

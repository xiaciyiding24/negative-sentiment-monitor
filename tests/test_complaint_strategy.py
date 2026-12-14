"""
单元测试 - 增强版投诉策略引擎
"""
import unittest
import tempfile
import os
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from complaint_strategy import ComplaintStrategyEngine, QuickEliminationStrategy
from fact_checker import FactChecker, EvidenceBuilder


class TestFactChecker(unittest.TestCase):
    """测试事实核实器"""
    
    def setUp(self):
        self.checker = FactChecker()
        self.company_data = {
            "公司名称": "阿里巴巴集团",
            "2024年营收": "9411.68亿元",
            "2024年净利润": "1294.7亿元",
            "成立时间": "1999年",
            "上市状态": "纽交所上市"
        }
    
    def test_numerical_contradiction(self):
        """测试数值矛盾检测"""
        content = "阿里巴巴2024年营收仅500亿元，利润为负"
        
        result = self.checker.check_all(content, self.company_data)
        
        # 应该检测到数值矛盾
        self.assertTrue(len(result["errors"]) > 0)
        
        # 检查是否有数值错误
        numerical_errors = [e for e in result["errors"] if e["type"] == "numerical_contradiction"]
        self.assertTrue(len(numerical_errors) > 0)
    
    def test_status_error(self):
        """测试状态错误检测"""
        content = "阿里巴巴已经破产倒闭，老板跑路了"
        
        result = self.checker.check_all(content, self.company_data)
        
        # 应该检测到状态错误
        status_errors = [e for e in result["errors"] if e["type"] == "status_error"]
        self.assertTrue(len(status_errors) > 0)
    
    def test_no_errors(self):
        """测试无错误情况"""
        content = "阿里巴巴是知名的互联网公司"
        
        result = self.checker.check_all(content, self.company_data)
        
        # 不应该有严重错误
        high_errors = [e for e in result["errors"] if e.get("severity") == "high"]
        self.assertEqual(len(high_errors), 0)
    
    def test_evidence_chain(self):
        """测试证据链生成"""
        content = "阿里巴巴营收500亿"
        
        result = self.checker.check_all(content, self.company_data)
        
        # 应该有证据链
        self.assertTrue(len(result["evidence_chain"]) > 0)
        
        # 应该有公司事实证据
        company_facts = [e for e in result["evidence_chain"] if e["type"] == "company_facts"]
        self.assertTrue(len(company_facts) > 0)
    
    def test_confidence_calculation(self):
        """测试置信度计算"""
        content = "阿里巴巴破产了，营收只有500亿"
        
        result = self.checker.check_all(content, self.company_data)
        
        # 置信度应该大于0
        self.assertGreater(result["confidence"], 0)


class TestEvidenceBuilder(unittest.TestCase):
    """测试证据构建器"""
    
    def test_build_for_complaint(self):
        """测试投诉证据构建"""
        content = "测试内容"
        company_data = {"公司名称": "测试公司"}
        errors = [{"type": "numerical_contradiction", "field": "营收", "expected": "100亿", "actual": "10亿"}]
        
        evidence = EvidenceBuilder.build_for_complaint(content, company_data, errors, "weibo")
        
        self.assertIn("测试内容", evidence)
        self.assertIn("营收", evidence)
    
    def test_build_short_evidence(self):
        """测试简短证据构建"""
        errors = [{"type": "numerical_contradiction", "field": "营收", "expected": "100亿", "actual": "10亿", "severity": "high"}]
        
        evidence = EvidenceBuilder.build_short_evidence(errors, 100)
        
        self.assertIn("营收", evidence)
        self.assertLessEqual(len(evidence), 100)


class TestComplaintStrategyEngine(unittest.TestCase):
    """测试投诉策略引擎"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        
        # 创建测试配置文件
        categories_path = os.path.join(self.temp_dir, "categories.json")
        adapters_path = os.path.join(self.temp_dir, "adapters.json")
        
        # 写入测试分类配置
        categories = {
            "categories": {
                "rumor_disinformation": {
                    "name": "网络谣言",
                    "priority": 1,
                    "takedown_rate": 0.90,
                    "keywords": ["谣言", "虚假"],
                    "regulatory_basis": ["《网络安全法》"],
                    "complaint_angle": "该内容属于网络谣言"
                }
            },
            "priority_order": ["rumor_disinformation"]
        }
        
        with open(categories_path, 'w', encoding='utf-8') as f:
            json.dump(categories, f, ensure_ascii=False)
        
        # 写入测试平台配置
        adapters = {
            "platforms": {
                "weibo": {
                    "name": "微博",
                    "max_length": 500,
                    "preferred_categories": ["rumor_disinformation"],
                    "features": {
                        "takedown_rate": 0.75,
                        "fast_channel": True
                    },
                    "complaint_tips": ["提供链接"],
                    "template_short": "举报：{url}\n问题：{reason_short}",
                    "template_full": "举报对象：{url}\n原因：{reason}\n证据：{evidence}"
                },
                "cac": {
                    "name": "中央网信办",
                    "max_length": 2000,
                    "preferred_categories": ["rumor_disinformation"],
                    "features": {
                        "takedown_rate": 0.90,
                        "fast_channel": True
                    },
                    "complaint_tips": ["提供完整信息"],
                    "template_short": "举报：{url}\n类型：{category}",
                    "template_full": "举报网址：{url}\n类型：{category}\n理由：{reason}"
                }
            }
        }
        
        with open(adapters_path, 'w', encoding='utf-8') as f:
            json.dump(adapters, f, ensure_ascii=False)
        
        self.engine = ComplaintStrategyEngine(categories_path, adapters_path)
        
        self.negative_item = {
            "title": "阿里巴巴涉嫌欺诈",
            "content": "该公司涉嫌虚假宣传和欺诈消费者",
            "url": "https://weibo.com/123456",
            "author": "test_user",
            "platform": "weibo",
            "publish_time": "2026-09-11"
        }
        
        self.company_data = {
            "公司名称": "阿里巴巴集团",
            "2024年营收": "9411.68亿元"
        }
    
    def tearDown(self):
        """测试后清理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_analyze_and_generate(self):
        """测试分析并生成投诉方案"""
        result = self.engine.analyze_and_generate(
            self.negative_item, self.company_data
        )
        
        self.assertIn("primary_plan", result)
        self.assertIn("alternative_plans", result)
        self.assertIn("estimated_success_rate", result)
        self.assertIn("action_steps", result)
    
    def test_primary_plan_structure(self):
        """测试主投诉方案结构"""
        result = self.engine.analyze_and_generate(
            self.negative_item, self.company_data
        )
        
        primary = result["primary_plan"]
        
        self.assertIn("platform_id", primary)
        self.assertIn("platform_name", primary)
        self.assertIn("category_name", primary)
        self.assertIn("text", primary)
        self.assertIn("length", primary)
        self.assertIn("within_limit", primary)
    
    def test_success_rate_estimation(self):
        """测试成功率预估"""
        result = self.engine.analyze_and_generate(
            self.negative_item, self.company_data
        )
        
        success_rate = result["estimated_success_rate"]
        
        self.assertGreaterEqual(success_rate, 0)
        self.assertLessEqual(success_rate, 1)
    
    def test_with_factual_errors(self):
        """测试有事实错误的情况"""
        # 修改内容，包含事实错误
        self.negative_item["content"] = "阿里巴巴2024年营收仅500亿元，已经破产"
        
        result = self.engine.analyze_and_generate(
            self.negative_item, self.company_data
        )
        
        # 应该检测到错误
        fact_check = result.get("fact_check_result", {})
        self.assertTrue(len(fact_check.get("errors", [])) > 0)


class TestQuickEliminationStrategy(unittest.TestCase):
    """测试快速消除策略"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        
        # 创建测试配置
        categories_path = os.path.join(self.temp_dir, "categories.json")
        adapters_path = os.path.join(self.temp_dir, "adapters.json")
        
        categories = {
            "categories": {
                "rumor_disinformation": {
                    "name": "网络谣言",
                    "priority": 1,
                    "takedown_rate": 0.90,
                    "keywords": ["谣言", "虚假"],
                    "regulatory_basis": ["《网络安全法》"],
                    "complaint_angle": "该内容属于网络谣言"
                }
            },
            "priority_order": ["rumor_disinformation"]
        }
        
        with open(categories_path, 'w', encoding='utf-8') as f:
            json.dump(categories, f, ensure_ascii=False)
        
        adapters = {
            "platforms": {
                "weibo": {
                    "name": "微博",
                    "max_length": 500,
                    "features": {"takedown_rate": 0.75}
                }
            }
        }
        
        with open(adapters_path, 'w', encoding='utf-8') as f:
            json.dump(adapters, f, ensure_ascii=False)
        
        engine = ComplaintStrategyEngine(categories_path, adapters_path)
        self.strategy = QuickEliminationStrategy(engine)
        
        self.negative_items = [
            {
                "title": "测试负面1",
                "content": "该公司涉嫌欺诈",
                "url": "https://weibo.com/111",
                "platform": "weibo"
            },
            {
                "title": "测试负面2",
                "content": "虚假宣传严重",
                "url": "https://weibo.com/222",
                "platform": "weibo"
            }
        ]
    
    def tearDown(self):
        """测试后清理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_generate_strategy(self):
        """测试生成策略"""
        result = self.strategy.generate_strategy(self.negative_items)
        
        self.assertIn("total_items", result)
        self.assertIn("batch_plans", result)
        self.assertIn("execution_order", result)
        self.assertIn("estimated_total_time", result)
        self.assertIn("estimated_success_rate", result)
        self.assertIn("action_summary", result)
        
        self.assertEqual(result["total_items"], 2)
    
    def test_batch_plans_structure(self):
        """测试批量方案结构"""
        result = self.strategy.generate_strategy(self.negative_items)
        
        batch_plans = result["batch_plans"]
        
        self.assertEqual(len(batch_plans), 2)
        
        for plan in batch_plans:
            self.assertIn("order", plan)
            self.assertIn("title", plan)
            self.assertIn("platform", plan)
            self.assertIn("success_rate", plan)
    
    def test_execution_order(self):
        """测试执行顺序"""
        result = self.strategy.generate_strategy(self.negative_items)
        
        execution_order = result["execution_order"]
        
        self.assertTrue(len(execution_order) > 0)
        
        # 检查顺序编号
        for i, item in enumerate(execution_order, 1):
            self.assertEqual(item["order"], i)
    
    def test_action_summary(self):
        """测试行动摘要"""
        result = self.strategy.generate_strategy(self.negative_items)
        
        summary = result["action_summary"]
        
        self.assertTrue(len(summary) > 0)
        self.assertTrue(any("共发现" in s for s in summary))


if __name__ == "__main__":
    unittest.main()

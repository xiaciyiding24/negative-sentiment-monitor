"""
单元测试 - 情感分析器
"""
import unittest
import tempfile
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from sentiment_analyzer import SentimentAnalyzer, KeywordMatcher, RuleEngine


class TestSentimentAnalyzer(unittest.TestCase):
    """测试情感分析器"""
    
    def setUp(self):
        """测试前准备"""
        # 创建临时词典文件
        self.temp_dir = tempfile.mkdtemp()
        self.dict_path = os.path.join(self.temp_dir, "test_dict.json")
        
        import json
        test_dict = {
            "negative_words": ["欺诈", "骗局", "造假", "违规", "投诉"],
            "positive_words": ["优秀", "卓越", "好评"],
            "severity_keywords": {
                "urgent": ["破产", "倒闭", "跑路"],
                "serious": ["处罚", "罚款"],
                "normal": ["投诉", "质疑"]
            }
        }
        
        with open(self.dict_path, 'w', encoding='utf-8') as f:
            json.dump(test_dict, f, ensure_ascii=False)
        
        self.sa = SentimentAnalyzer(self.dict_path)
    
    def tearDown(self):
        """测试后清理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_analyze_negative(self):
        """测试负面文本分析"""
        text = "该公司涉嫌欺诈和造假,已被多次投诉"
        result = self.sa.analyze(text, ["该公司"])
        
        self.assertTrue(result["is_negative"])
        self.assertLess(result["sentiment_score"], 0)
        self.assertIn("欺诈", result["matched_negative"])
        self.assertIn("造假", result["matched_negative"])
        self.assertIn("投诉", result["matched_negative"])
    
    def test_analyze_positive(self):
        """测试正面文本分析"""
        text = "该公司产品优秀,获得用户好评"
        result = self.sa.analyze(text, ["该公司"])
        
        self.assertFalse(result["is_negative"])
        self.assertGreater(result["sentiment_score"], 0)
        self.assertIn("优秀", result["matched_positive"])
        self.assertIn("好评", result["matched_positive"])
    
    def test_analyze_neutral(self):
        """测试中性文本分析"""
        text = "该公司今天发布了新产品"
        result = self.sa.analyze(text, ["该公司"])
        
        self.assertFalse(result["is_negative"])
        self.assertEqual(result["sentiment_score"], 0.0)
    
    def test_severity_urgent(self):
        """测试紧急程度判断"""
        text = "该公司破产倒闭,老板跑路"
        result = self.sa.analyze(text, ["该公司"])
        
        self.assertEqual(result["severity"], "urgent")
    
    def test_severity_serious(self):
        """测试严重程度判断"""
        text = "该公司被处罚罚款"
        result = self.sa.analyze(text, ["该公司"])
        
        self.assertEqual(result["severity"], "serious")
    
    def test_severity_normal(self):
        """测试一般程度判断"""
        text = "该公司被投诉质疑"
        result = self.sa.analyze(text, ["该公司"])
        
        self.assertEqual(result["severity"], "normal")
    
    def test_batch_analyze(self):
        """测试批量分析"""
        texts = [
            "该公司涉嫌欺诈",
            "该公司产品优秀",
            "该公司今天发布新产品"
        ]
        
        results = self.sa.batch_analyze(texts, ["该公司"])
        
        self.assertEqual(len(results), 3)
        self.assertTrue(results[0]["is_negative"])
        self.assertFalse(results[1]["is_negative"])
        self.assertFalse(results[2]["is_negative"])
    
    def test_filter_negative(self):
        """测试过滤负面舆情"""
        items = [
            {"title": "该公司涉嫌欺诈", "content": "详细内容"},
            {"title": "该公司产品优秀", "content": "详细内容"},
            {"title": "该公司被投诉", "content": "详细内容"}
        ]
        
        negative_items = self.sa.filter_negative(items, ["该公司"])
        
        self.assertEqual(len(negative_items), 2)
        self.assertIn("sentiment_analysis", negative_items[0])


class TestKeywordMatcher(unittest.TestCase):
    """测试关键词匹配器"""
    
    def setUp(self):
        self.km = KeywordMatcher()
    
    def test_match_simple(self):
        """测试简单匹配"""
        text = "该公司涉嫌欺诈和造假"
        keywords = ["欺诈", "造假", "违规"]
        
        result = self.km.match(text, keywords)
        
        self.assertTrue(result["matched"])
        self.assertEqual(result["match_count"], 2)
        self.assertIn("欺诈", result["matched_keywords"])
        self.assertIn("造假", result["matched_keywords"])
    
    def test_match_regex(self):
        """测试正则表达式匹配"""
        text = "该公司被罚款100万元"
        patterns = [r"罚款\d+万元"]
        
        result = self.km.match(text, patterns, use_regex=True)
        
        self.assertTrue(result["matched"])
        self.assertGreater(result["match_count"], 0)


class TestRuleEngine(unittest.TestCase):
    """测试规则引擎"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.rules_path = os.path.join(self.temp_dir, "test_rules.json")
        
        import json
        test_rules = [
            {
                "name": "虚假宣传",
                "type": "keyword",
                "keywords": ["虚假宣传", "夸大宣传"],
                "severity": "serious",
                "confidence": 0.8
            },
            {
                "name": "质量问题",
                "type": "keyword",
                "keywords": ["质量问题", "不合格"],
                "severity": "normal",
                "confidence": 0.7
            }
        ]
        
        with open(self.rules_path, 'w', encoding='utf-8') as f:
            json.dump(test_rules, f, ensure_ascii=False)
        
        self.re = RuleEngine(self.rules_path)
    
    def tearDown(self):
        """测试后清理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_apply_rules_match(self):
        """测试规则匹配"""
        text = "该公司涉嫌虚假宣传"
        result = self.re.apply_rules(text)
        
        self.assertTrue(result["is_negative"])
        self.assertEqual(result["severity"], "serious")
        self.assertIn("虚假宣传", result["matched_rules"])
    
    def test_apply_rules_no_match(self):
        """测试规则不匹配"""
        text = "该公司产品优秀"
        result = self.re.apply_rules(text)
        
        self.assertFalse(result["is_negative"])
        self.assertEqual(len(result["matched_rules"]), 0)
    
    def test_add_rule(self):
        """测试添加规则"""
        new_rule = {
            "name": "测试规则",
            "type": "keyword",
            "keywords": ["测试"],
            "severity": "normal",
            "confidence": 0.5
        }
        
        self.re.add_rule(new_rule)
        
        text = "这是一个测试"
        result = self.re.apply_rules(text)
        
        self.assertTrue(result["is_negative"])
        self.assertIn("测试规则", result["matched_rules"])


if __name__ == '__main__':
    unittest.main()

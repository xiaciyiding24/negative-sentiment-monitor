"""
单元测试 - 数据导出模块
"""
import unittest
import tempfile
import os
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from export_manager import ExcelExporter, WordExporter, ChartGenerator


class TestExcelExporter(unittest.TestCase):
    """测试Excel导出器"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.exporter = ExcelExporter(self.temp_dir)
        
        self.test_data = [
            {
                "platform": "微博",
                "title": "测试舆情1",
                "author": "用户A",
                "publish_time": "2026-09-11 10:00:00",
                "sentiment": "negative",
                "severity": "serious",
                "url": "https://weibo.com/1",
                "content": "这是测试内容1"
            },
            {
                "platform": "知乎",
                "title": "测试舆情2",
                "author": "用户B",
                "publish_time": "2026-09-11 11:00:00",
                "sentiment": "positive",
                "severity": "normal",
                "url": "https://zhihu.com/2",
                "content": "这是测试内容2"
            },
            {
                "platform": "微博",
                "title": "测试舆情3",
                "author": "用户C",
                "publish_time": "2026-09-11 12:00:00",
                "sentiment": "neutral",
                "severity": "normal",
                "url": "https://weibo.com/3",
                "content": "这是测试内容3"
            }
        ]
    
    def tearDown(self):
        """测试后清理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_export_sentiment_data(self):
        """测试导出舆情数据"""
        filepath = self.exporter.export_sentiment_data(self.test_data)
        
        self.assertTrue(os.path.exists(filepath))
        self.assertTrue(filepath.endswith('.xlsx') or filepath.endswith('.csv'))
    
    def test_export_complaint_records(self):
        """测试导出投诉记录"""
        records = [
            {
                "complaint_time": "2026-09-11 10:00:00",
                "platform": "微博",
                "channel": "微博投诉",
                "category": "虚假信息",
                "complaint_number": "TS001",
                "status": "submitted",
                "url": "https://weibo.com/1",
                "complaint_text": "测试投诉文案"
            }
        ]
        
        filepath = self.exporter.export_complaint_records(records)
        
        self.assertTrue(os.path.exists(filepath))
    
    def test_export_spread_analysis(self):
        """测试导出传播分析"""
        spread_data = {
            "total_originals": 10,
            "total_reposts": 50,
            "total_derivations": 20,
            "high_risk_derivations": 5,
            "platform_distribution": {
                "微博": 20,
                "知乎": 15,
                "微信": 10,
                "头条": 5
            }
        }
        
        filepath = self.exporter.export_spread_analysis(spread_data)
        
        self.assertTrue(os.path.exists(filepath))
    
    def test_export_with_custom_filename(self):
        """测试自定义文件名导出"""
        filepath = self.exporter.export_sentiment_data(self.test_data, "自定义名称.xlsx")
        
        self.assertTrue(os.path.exists(filepath))
        self.assertIn("自定义名称", filepath)


class TestWordExporter(unittest.TestCase):
    """测试Word导出器"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.exporter = WordExporter(self.temp_dir)
        
        self.report_data = {
            "overview": {
                "total": 100,
                "negative": 20,
                "negative_rate": "20%"
            },
            "platform_distribution": {
                "微博": 40,
                "知乎": 30,
                "微信": 20,
                "头条": 10
            },
            "negative_items": [
                {
                    "title": "测试负面舆情",
                    "platform": "微博",
                    "author": "用户A",
                    "publish_time": "2026-09-11",
                    "url": "https://weibo.com/1"
                }
            ],
            "complaint_stats": {
                "total": 15,
                "success": 10,
                "success_rate": "66.7%"
            },
            "risk_level": "medium",
            "suggestions": [
                "1. 加强监控",
                "2. 及时处理",
                "3. 建立预案"
            ]
        }
    
    def tearDown(self):
        """测试后清理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_export_sentiment_report(self):
        """测试导出舆情分析报告"""
        filepath = self.exporter.export_sentiment_report(self.report_data)
        
        self.assertTrue(os.path.exists(filepath))
        self.assertTrue(filepath.endswith('.docx') or filepath.endswith('.txt'))
    
    def test_export_archive_report(self):
        """测试导出存档报告"""
        archive_data = {
            "archive_id": "ARCH-20260911-001",
            "created_at": "2026-09-11 10:00:00",
            "status": "resolved",
            "original_platform": "微博",
            "original_title": "测试舆情",
            "original_url": "https://weibo.com/1",
            "original_content": "测试内容",
            "complaint_channel": "微博投诉",
            "complaint_number": "TS001",
            "takedown_success": True,
            "takedown_time": "2026-09-12 10:00:00",
            "timeline": [
                {"action_time": "2026-09-11 10:00:00", "action_detail": "创建存档"},
                {"action_time": "2026-09-11 10:05:00", "action_detail": "提交投诉"}
            ],
            "lessons_learned": "投诉文案要精准",
            "problems_encountered": "处理周期较长",
            "improvement_suggestions": "建立模板库"
        }
        
        filepath = self.exporter.export_archive_report(archive_data)
        
        self.assertTrue(os.path.exists(filepath))
    
    def test_export_with_custom_filename(self):
        """测试自定义文件名导出"""
        filepath = self.exporter.export_sentiment_report(self.report_data, "自定义报告.docx")
        
        self.assertTrue(os.path.exists(filepath))
        self.assertIn("自定义报告", filepath)


class TestChartGenerator(unittest.TestCase):
    """测试图表生成器"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.generator = ChartGenerator(self.temp_dir)
    
    def tearDown(self):
        """测试后清理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_generate_sentiment_pie(self):
        """测试生成情感分布饼图"""
        sentiment_data = {
            "positive": 30,
            "negative": 20,
            "neutral": 50
        }
        
        filepath = self.generator.generate_sentiment_pie(sentiment_data)
        
        # matplotlib可能不可用，返回None也是正常的
        if filepath:
            self.assertTrue(os.path.exists(filepath))
            self.assertTrue(filepath.endswith('.png'))
    
    def test_generate_platform_bar(self):
        """测试生成平台分布柱状图"""
        platform_data = {
            "微博": 40,
            "知乎": 30,
            "微信": 20,
            "头条": 10
        }
        
        filepath = self.generator.generate_platform_bar(platform_data)
        
        if filepath:
            self.assertTrue(os.path.exists(filepath))
            self.assertTrue(filepath.endswith('.png'))
    
    def test_generate_timeline_chart(self):
        """测试生成时间趋势图"""
        timeline_data = [
            {"date": "2026-09-01", "count": 10},
            {"date": "2026-09-02", "count": 15},
            {"date": "2026-09-03", "count": 8},
            {"date": "2026-09-04", "count": 20},
            {"date": "2026-09-05", "count": 12}
        ]
        
        filepath = self.generator.generate_timeline_chart(timeline_data)
        
        if filepath:
            self.assertTrue(os.path.exists(filepath))
            self.assertTrue(filepath.endswith('.png'))
    
    def test_generate_risk_level_bar(self):
        """测试生成风险等级分布图"""
        risk_data = {
            "critical": 5,
            "high": 10,
            "medium": 20,
            "low": 30
        }
        
        filepath = self.generator.generate_risk_level_bar(risk_data)
        
        if filepath:
            self.assertTrue(os.path.exists(filepath))
            self.assertTrue(filepath.endswith('.png'))
    
    def test_generate_severity_heatmap(self):
        """测试生成严重程度热力图"""
        severity_data = {
            "严重": 10,
            "一般": 20,
            "轻微": 30
        }
        
        filepath = self.generator.generate_severity_heatmap(severity_data)
        
        if filepath:
            self.assertTrue(os.path.exists(filepath))
            self.assertTrue(filepath.endswith('.png'))
    
    def test_generate_spread_network(self):
        """测试生成传播链路图"""
        spread_data = {
            "platform_distribution": {
                "微博": 20,
                "知乎": 15,
                "微信": 10,
                "头条": 5
            }
        }
        
        filepath = self.generator.generate_spread_network(spread_data)
        
        if filepath:
            self.assertTrue(os.path.exists(filepath))
            self.assertTrue(filepath.endswith('.png'))
    
    def test_generate_wordcloud(self):
        """测试生成热词云图"""
        keywords_data = {
            "舆情": 100,
            "负面": 80,
            "投诉": 60,
            "处理": 50,
            "监控": 40
        }
        
        filepath = self.generator.generate_wordcloud(keywords_data)
        
        # wordcloud 可能未安装
        if filepath:
            self.assertTrue(os.path.exists(filepath))
            self.assertTrue(filepath.endswith('.png'))


if __name__ == "__main__":
    unittest.main()

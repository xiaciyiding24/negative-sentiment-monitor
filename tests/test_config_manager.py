"""
单元测试 - 配置管理器
"""
import unittest
import tempfile
import os
from pathlib import Path
import sys

# 添加 scripts 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from config_manager import ConfigManager


class TestConfigManager(unittest.TestCase):
    """测试配置管理器"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_path = os.path.join(self.temp_dir, "test_monitors.json")
        self.cm = ConfigManager(self.config_path)
    
    def tearDown(self):
        """测试后清理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_add_monitor(self):
        """测试添加监控对象"""
        monitor = self.cm.add_monitor(
            name="测试公司",
            type="company",
            keywords=["测试", "公司"],
            aliases=["测试集团"]
        )
        
        self.assertIsNotNone(monitor)
        self.assertEqual(monitor["name"], "测试公司")
        self.assertEqual(monitor["type"], "company")
        self.assertIn("测试", monitor["keywords"])
        self.assertIn("测试集团", monitor["aliases"])
    
    def test_get_monitor(self):
        """测试获取监控对象"""
        monitor = self.cm.add_monitor("测试", "company", ["测试"])
        monitor_id = monitor["id"]
        
        retrieved = self.cm.get_monitor(monitor_id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved["id"], monitor_id)
    
    def test_update_monitor(self):
        """测试更新监控对象"""
        monitor = self.cm.add_monitor("测试", "company", ["测试"])
        monitor_id = monitor["id"]
        
        updated = self.cm.update_monitor(monitor_id, name="新名称")
        self.assertEqual(updated["name"], "新名称")
    
    def test_delete_monitor(self):
        """测试删除监控对象"""
        monitor = self.cm.add_monitor("测试", "company", ["测试"])
        monitor_id = monitor["id"]
        
        result = self.cm.delete_monitor(monitor_id)
        self.assertTrue(result)
        
        retrieved = self.cm.get_monitor(monitor_id)
        self.assertIsNone(retrieved)
    
    def test_get_monitors_by_type(self):
        """测试按类型获取监控对象"""
        self.cm.add_monitor("公司1", "company", ["公司1"])
        self.cm.add_monitor("产品1", "product", ["产品1"])
        self.cm.add_monitor("公司2", "company", ["公司2"])
        
        companies = self.cm.get_monitors(type="company")
        self.assertEqual(len(companies), 2)
        
        products = self.cm.get_monitors(type="product")
        self.assertEqual(len(products), 1)
    
    def test_enable_disable_monitor(self):
        """测试启用/禁用监控对象"""
        monitor = self.cm.add_monitor("测试", "company", ["测试"])
        monitor_id = monitor["id"]
        
        # 禁用
        self.cm.disable_monitor(monitor_id)
        retrieved = self.cm.get_monitor(monitor_id)
        self.assertFalse(retrieved["enabled"])
        
        # 启用
        self.cm.enable_monitor(monitor_id)
        retrieved = self.cm.get_monitor(monitor_id)
        self.assertTrue(retrieved["enabled"])
    
    def test_get_all_keywords(self):
        """测试获取所有关键词"""
        self.cm.add_monitor("公司1", "company", ["关键词1", "关键词2"], ["别名1"])
        self.cm.add_monitor("公司2", "company", ["关键词3"], ["别名2"])
        
        keywords = self.cm.get_all_keywords()
        self.assertIn("关键词1", keywords)
        self.assertIn("关键词2", keywords)
        self.assertIn("关键词3", keywords)
        self.assertIn("别名1", keywords)
        self.assertIn("别名2", keywords)


if __name__ == '__main__':
    unittest.main()

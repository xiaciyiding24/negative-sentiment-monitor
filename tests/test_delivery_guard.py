"""
交付守卫测试 - 验证交付物完整性
"""
import unittest
from pathlib import Path
import json


class TestDeliveryGuard(unittest.TestCase):
    """交付守卫测试"""
    
    def setUp(self):
        """测试前准备"""
        self.root = Path(__file__).parent.parent
    
    def test_plugin_json_exists(self):
        """测试 plugin.json 存在"""
        plugin_path = self.root / ".codebuddy-plugin" / "plugin.json"
        self.assertTrue(plugin_path.exists(), "plugin.json 不存在")
    
    def test_plugin_json_fields(self):
        """测试 plugin.json 字段完整性"""
        plugin_path = self.root / ".codebuddy-plugin" / "plugin.json"
        
        with open(plugin_path, 'r', encoding='utf-8') as f:
            plugin = json.load(f)
        
        # 必填字段
        required_fields = ["name", "version", "description", "displayName",
                          "displayDescription", "categoryId", "expertType",
                          "agentName", "profession", "tags", "avatar", "agents",
                          "defaultInitPrompt", "quickPrompts"]
        
        for field in required_fields:
            self.assertIn(field, plugin, f"缺少必填字段: {field}")
        
        # 字段类型检查
        self.assertIsInstance(plugin["description"], str, "description 必须是字符串")
        self.assertIsInstance(plugin["displayName"], dict, "displayName 必须是对象")
        self.assertIsInstance(plugin["tags"], list, "tags 必须是数组")
        self.assertEqual(len(plugin["tags"]), 3, "tags 必须有 3 个元素")
        self.assertIsInstance(plugin["agents"], list, "agents 必须是数组")
        
        # defaultInitPrompt 与 quickPrompts[0] 一致性
        self.assertEqual(
            plugin["defaultInitPrompt"]["zh"],
            plugin["quickPrompts"][0]["zh"],
            "defaultInitPrompt.zh 必须与 quickPrompts[0].zh 一致"
        )
        self.assertEqual(
            plugin["defaultInitPrompt"]["en"],
            plugin["quickPrompts"][0]["en"],
            "defaultInitPrompt.en 必须与 quickPrompts[0].en 一致"
        )
        
        # displayDescription.zh 字数检查
        desc_zh = plugin["displayDescription"]["zh"]
        self.assertGreaterEqual(len(desc_zh), 40, "displayDescription.zh 至少 40 字")
        self.assertLessEqual(len(desc_zh), 50, "displayDescription.zh 最多 50 字")
    
    def test_agent_file_exists(self):
        """测试 agent 文件存在"""
        agent_path = self.root / "agents" / "negative-sentiment-monitor.md"
        self.assertTrue(agent_path.exists(), "agent 文件不存在")
    
    def test_avatar_exists(self):
        """头像由平台自动生成：plugin.json 保留 avatar 字段即可，不要求仓库内 avatars 目录"""
        plugin_path = self.root / ".codebuddy-plugin" / "plugin.json"
        with open(plugin_path, 'r', encoding='utf-8') as f:
            plugin = json.load(f)
        self.assertIn("avatar", plugin, "plugin.json 缺少 avatar 字段")
        self.assertIsInstance(plugin["avatar"], str, "avatar 必须是字符串")
    
    def test_scripts_count(self):
        """测试 scripts 目录文件数量"""
        scripts_dir = self.root / "scripts"
        py_files = list(scripts_dir.glob("*.py"))
        
        # 至少包含核心模块
        self.assertGreaterEqual(len(py_files), 8, "scripts 目录至少 8 个 Python 文件")
        
        # 检查核心文件
        core_files = [
            "database.py", "config_manager.py", "dialog_parser.py",
            "knowledge_sync.py", "search_engine.py", "sentiment_analyzer.py",
            "complaint_generator.py", "complaint_submitter.py",
            "scheduler.py", "calendar_sync.py"
        ]
        
        for core_file in core_files:
            file_path = scripts_dir / core_file
            self.assertTrue(file_path.exists(), f"核心文件不存在: {core_file}")
    
    def test_crawlers_count(self):
        """测试爬虫文件数量（扁平化后）"""
        scripts_dir = self.root / "scripts"
        crawler_files = list(scripts_dir.glob("crawler_*.py"))
        
        # 至少包含基类和 4 个分类
        self.assertGreaterEqual(len(crawler_files), 5, "scripts 目录至少 5 个 crawler_*.py 文件")
        
        # 检查核心文件
        core_files = [
            "crawler_base_crawler.py", "crawler_media_crawlers.py", "crawler_social_crawlers.py",
            "crawler_ai_crawlers.py", "crawler_forum_crawlers.py"
        ]
        
        for core_file in core_files:
            file_path = scripts_dir / core_file
            self.assertTrue(file_path.exists(), f"爬虫文件不存在: {core_file}")
    
    def test_tests_count(self):
        """测试 tests 目录文件数量"""
        tests_dir = self.root / "tests"
        py_files = list(tests_dir.glob("test_*.py"))
        
        # 至少包含 5 个测试文件
        self.assertGreaterEqual(len(py_files), 5, "tests 目录至少 5 个测试文件")
    
    def test_data_files(self):
        """测试 data 目录配置文件"""
        data_dir = self.root / "data"
        
        # 检查配置文件
        config_files = [
            "sentiment_dict.json",
            "negative_rules.json"
        ]
        
        for config_file in config_files:
            file_path = data_dir / config_file
            self.assertTrue(file_path.exists(), f"配置文件不存在: {config_file}")
    
    def test_no_binary_files(self):
        """测试无二进制文件入库"""
        binary_exts = [".pyc", ".pyo", ".pyd", ".so", ".dll", ".exe"]
        
        for ext in binary_exts:
            # 排除 __pycache__ 目录中的文件
            binary_files = [f for f in self.root.rglob(f"*{ext}")
                          if "__pycache__" not in str(f)]
            self.assertEqual(len(binary_files), 0, f"存在二进制文件: {ext}")
    
    def test_no_cache_dirs(self):
        """测试无缓存目录(打包时排除)"""
        # 此测试仅验证打包脚本会排除缓存目录
        # 实际测试环境中允许存在 .pytest_cache
        # 但打包时应排除
        import zipfile
        zip_files = list(self.root.rglob("*.zip"))
        
        for zip_file in zip_files:
            if "expert" in zip_file.name:
                with zipfile.ZipFile(zip_file, 'r') as zf:
                    for name in zf.namelist():
                        self.assertNotIn(".pytest_cache", name, f"打包文件包含缓存目录: {name}")
                        self.assertNotIn("__pycache__", name, f"打包文件包含缓存目录: {name}")
    
    def test_directory_depth(self):
        """测试目录层级不超过两级(打包时)"""
        max_depth = 3  # 根目录/二级目录/文件
        
        for path in self.root.rglob("*"):
            if path.is_file():
                # 排除缓存目录
                if any(cache in str(path) for cache in ["__pycache__", ".pytest_cache", ".git"]):
                    continue
                
                relative = path.relative_to(self.root)
                depth = len(relative.parts)
                
                # 严格限制最大深度为 3（顶层目录/二级目录/文件）
                self.assertLessEqual(depth, max_depth,
                                   f"文件层级超限: {relative} (深度 {depth})")


if __name__ == '__main__':
    unittest.main()

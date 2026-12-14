"""
knowledge_sync 测试 - Obsidian 适配器 / 适配器注册 / Local 适配器幂等
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from knowledge_sync import (
    KnowledgeSync, ObsidianAdapter, LocalKnowledgeAdapter,
    BaseKnowledgeAdapter,
)


class TestObsidianAdapter(unittest.TestCase):
    """Obsidian 仓库适配器"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.vault = os.path.join(self.tmp, "vault")
        self.ad = ObsidianAdapter({"vault_path": self.vault,
                                   "folder": "舆情监控"})

    def _read_doc(self, title):
        path = self.ad.target_dir / f"{title}.md"
        return path.read_text(encoding="utf-8")

    def test_connection_after_init(self):
        self.assertTrue(self.ad.test_connection())

    def test_upload_creates_frontmatter(self):
        ok = self.ad.upload_document("事件A", "正文内容", {"severity": "serious"})
        self.assertTrue(ok)
        raw = self._read_doc("事件A")
        self.assertTrue(raw.startswith("---"))
        self.assertIn('title: "事件A"', raw)
        self.assertIn("tags: [负面舆情]", raw)
        self.assertIn("severity: \"serious\"", raw)
        self.assertIn("# 事件A", raw)

    def test_wiki_links_rendered(self):
        self.ad.upload_document("主文档", "内容", {"related": ["关联文档A", "关联文档B"]})
        raw = self._read_doc("主文档")
        self.assertIn("[[关联文档A]]", raw)
        self.assertIn("[[关联文档B]]", raw)

    def test_illegal_filename_sanitized(self):
        self.ad.upload_document('非法/文件:名*', "内容")
        files = list(self.ad.target_dir.glob("*.md"))
        self.assertEqual(len(files), 1)
        self.assertNotIn(":", files[0].name)

    def test_download_strips_frontmatter(self):
        self.ad.upload_document("文档X", "正文本体")
        docs = self.ad.list_documents()
        got = self.ad.download_document(docs[0]["id"])
        self.assertIn("正文本体", got["content"])
        self.assertFalse(got["content"].startswith("---"))

    def test_search_matches_content_and_title(self):
        self.ad.upload_document("标题甲", "独有关键词量子波动")
        self.ad.upload_document("标题乙", "普通内容")
        self.assertEqual(len(self.ad.search_documents("量子波动")), 1)
        self.assertEqual(len(self.ad.search_documents("标题乙")), 1)

    def test_idempotent_update(self):
        self.ad.upload_document("同一标题", "第一版")
        self.ad.upload_document("同一标题", "第二版")
        self.assertEqual(len(self.ad.list_documents()), 1)
        raw = self._read_doc("同一标题")
        self.assertIn("第二版", raw)

    def test_download_missing_returns_none(self):
        self.assertIsNone(self.ad.download_document("nonexistent"))

    def test_default_tags_applied(self):
        self.ad.upload_document("无元数据文档", "内容")
        raw = self._read_doc("无元数据文档")
        self.assertIn("source: \"negative-sentiment-monitor\"", raw)


class TestAdapterRegistration(unittest.TestCase):
    """适配器类型注册"""

    def test_obsidian_type_registered(self):
        tmp = tempfile.mkdtemp()
        cfgp = os.path.join(tmp, "kb.json")
        with open(cfgp, "w", encoding="utf-8") as f:
            json.dump({
                "default_adapter": "obs",
                "adapters": {"obs": {"type": "obsidian",
                                     "vault_path": os.path.join(tmp, "v")}},
            }, f)
        ks = KnowledgeSync(cfgp)
        adapter = ks.get_adapter("obs")
        self.assertIsInstance(adapter, ObsidianAdapter)

    def test_default_local_adapter(self):
        tmp = tempfile.mkdtemp()
        cfgp = os.path.join(tmp, "kb.json")
        with open(cfgp, "w", encoding="utf-8") as f:
            json.dump({"default_adapter": "local",
                       "adapters": {"local": {
                           "type": "local",
                           "base_path": os.path.join(tmp, "kb")}}}, f)
        ks = KnowledgeSync(cfgp)
        self.assertIsInstance(ks.get_adapter(), LocalKnowledgeAdapter)

    def test_unknown_adapter_type_skipped(self):
        tmp = tempfile.mkdtemp()
        cfgp = os.path.join(tmp, "kb.json")
        with open(cfgp, "w", encoding="utf-8") as f:
            json.dump({"adapters": {"bad": {"type": "nonexistent"}}}, f)
        ks = KnowledgeSync(cfgp)
        self.assertEqual(ks.adapters, {})


class TestLocalAdapterCompat(unittest.TestCase):
    """Local 适配器回归"""

    def test_upload_list_search(self):
        tmp = tempfile.mkdtemp()
        ad = LocalKnowledgeAdapter({"base_path": os.path.join(tmp, "kb")})
        ad.upload_document("本地文档", "本地内容")
        self.assertEqual(len(ad.list_documents()), 1)
        self.assertEqual(len(ad.search_documents("本地文档")), 1)


if __name__ == "__main__":
    unittest.main()

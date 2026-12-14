"""
知识库同步模块 - 支持 ima/dify/Obsidian 多平台同步
"""
import json
import os
import re
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from pathlib import Path
from datetime import datetime


class BaseKnowledgeAdapter(ABC):
    """知识库适配器基类"""
    
    def __init__(self, config: Dict):
        """初始化适配器"""
        self.config = config
    
    @abstractmethod
    def test_connection(self) -> bool:
        """测试连接"""
        pass
    
    @abstractmethod
    def upload_document(self, title: str, content: str, metadata: Dict = None) -> bool:
        """上传文档"""
        pass
    
    @abstractmethod
    def download_document(self, doc_id: str) -> Optional[Dict]:
        """下载文档"""
        pass
    
    @abstractmethod
    def search_documents(self, query: str) -> List[Dict]:
        """搜索文档"""
        pass
    
    @abstractmethod
    def list_documents(self) -> List[Dict]:
        """列出所有文档"""
        pass


class ImaAdapter(BaseKnowledgeAdapter):
    """ima.qq.com 知识库适配器"""
    
    def __init__(self, config: Dict):
        super().__init__(config)
        self.api_key = config.get("api_key", "")
        self.base_url = "https://ima.qq.com/api/v1"
    
    def test_connection(self) -> bool:
        """测试 ima 连接"""
        if not self.api_key:
            return False
        
        try:
            import requests
            response = requests.get(
                f"{self.base_url}/health",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            print(f"[IMA] 连接测试失败: {e}")
            return False
    
    def upload_document(self, title: str, content: str, metadata: Dict = None) -> bool:
        """上传文档到 ima"""
        if not self.api_key:
            print(f"[IMA] API Key 未配置")
            return False
        
        try:
            import requests
            
            payload = {
                "title": title,
                "content": content,
                "metadata": metadata or {}
            }
            
            response = requests.post(
                f"{self.base_url}/documents",
                json=payload,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                print(f"[IMA] 文档上传成功: {title}")
                return True
            else:
                print(f"[IMA] 上传失败: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"[IMA] 上传异常: {e}")
            return False
    
    def download_document(self, doc_id: str) -> Optional[Dict]:
        """从 ima 下载文档"""
        if not self.api_key:
            return None
        
        try:
            import requests
            
            response = requests.get(
                f"{self.base_url}/documents/{doc_id}",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"[IMA] 下载失败: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"[IMA] 下载异常: {e}")
            return None
    
    def search_documents(self, query: str) -> List[Dict]:
        """搜索 ima 文档"""
        if not self.api_key:
            return []
        
        try:
            import requests
            
            response = requests.get(
                f"{self.base_url}/documents/search",
                params={"q": query},
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json().get("documents", [])
            else:
                print(f"[IMA] 搜索失败: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"[IMA] 搜索异常: {e}")
            return []
    
    def list_documents(self) -> List[Dict]:
        """列出 ima 所有文档"""
        if not self.api_key:
            return []
        
        try:
            import requests
            
            response = requests.get(
                f"{self.base_url}/documents",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json().get("documents", [])
            else:
                print(f"[IMA] 列表失败: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"[IMA] 列表异常: {e}")
            return []


class DifyAdapter(BaseKnowledgeAdapter):
    """Dify 知识库适配器"""
    
    def __init__(self, config: Dict):
        super().__init__(config)
        self.api_key = config.get("api_key", "")
        self.base_url = config.get("base_url", "https://api.dify.ai/v1")
        self.dataset_id = config.get("dataset_id", "")
    
    def test_connection(self) -> bool:
        """测试 Dify 连接"""
        if not self.api_key or not self.dataset_id:
            return False
        
        try:
            import requests
            response = requests.get(
                f"{self.base_url}/datasets/{self.dataset_id}",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            print(f"[Dify] 连接测试失败: {e}")
            return False
    
    def upload_document(self, title: str, content: str, metadata: Dict = None) -> bool:
        """上传文档到 Dify"""
        if not self.api_key or not self.dataset_id:
            print(f"[Dify] API Key 或 Dataset ID 未配置")
            return False
        
        try:
            import requests
            
            # Dify 上传文档需要先创建文档，再上传内容
            # 1. 创建文档
            create_payload = {
                "name": title,
                "indexing_technique": "high_quality",
                "process_rule": {
                    "mode": "automatic"
                }
            }
            
            create_response = requests.post(
                f"{self.base_url}/datasets/{self.dataset_id}/documents",
                json=create_payload,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                timeout=30
            )
            
            if create_response.status_code not in [200, 201]:
                print(f"[Dify] 创建文档失败: {create_response.status_code}")
                return False
            
            document_id = create_response.json().get("id")
            
            # 2. 上传文档内容
            upload_payload = {
                "content": content,
                "metadata": metadata or {}
            }
            
            upload_response = requests.post(
                f"{self.base_url}/datasets/{self.dataset_id}/documents/{document_id}/segments",
                json=upload_payload,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                timeout=30
            )
            
            if upload_response.status_code in [200, 201]:
                print(f"[Dify] 文档上传成功: {title}")
                return True
            else:
                print(f"[Dify] 上传内容失败: {upload_response.status_code}")
                return False
                
        except Exception as e:
            print(f"[Dify] 上传异常: {e}")
            return False
    
    def download_document(self, doc_id: str) -> Optional[Dict]:
        """从 Dify 下载文档"""
        if not self.api_key or not self.dataset_id:
            return None
        
        try:
            import requests
            
            response = requests.get(
                f"{self.base_url}/datasets/{self.dataset_id}/documents/{doc_id}",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"[Dify] 下载失败: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"[Dify] 下载异常: {e}")
            return None
    
    def search_documents(self, query: str) -> List[Dict]:
        """搜索 Dify 文档"""
        if not self.api_key or not self.dataset_id:
            return []
        
        try:
            import requests
            
            response = requests.get(
                f"{self.base_url}/datasets/{self.dataset_id}/documents",
                params={"keyword": query},
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json().get("data", [])
            else:
                print(f"[Dify] 搜索失败: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"[Dify] 搜索异常: {e}")
            return []
    
    def list_documents(self) -> List[Dict]:
        """列出 Dify 所有文档"""
        if not self.api_key or not self.dataset_id:
            return []
        
        try:
            import requests
            
            response = requests.get(
                f"{self.base_url}/datasets/{self.dataset_id}/documents",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json().get("data", [])
            else:
                print(f"[Dify] 列表失败: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"[Dify] 列表异常: {e}")
            return []


class LocalKnowledgeAdapter(BaseKnowledgeAdapter):
    """本地知识库适配器(Markdown + JSON 索引)"""
    
    def __init__(self, config: Dict):
        super().__init__(config)
        self.base_path = Path(config.get("base_path", "knowledge_base"))
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.index_file = self.base_path / "index.json"
        self.index = self._load_index()
    
    def _load_index(self) -> Dict:
        """加载索引文件"""
        if self.index_file.exists():
            with open(self.index_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {"documents": []}
    
    def _save_index(self):
        """保存索引文件"""
        with open(self.index_file, 'w', encoding='utf-8') as f:
            json.dump(self.index, f, ensure_ascii=False, indent=2)
    
    def test_connection(self) -> bool:
        """测试本地连接(始终可用)"""
        return True
    
    def upload_document(self, title: str, content: str, metadata: Dict = None) -> bool:
        """上传文档到本地知识库"""
        try:
            # 生成文档 ID
            doc_id = self._generate_doc_id(title)
            
            # 保存 Markdown 文件
            doc_path = self.base_path / f"{doc_id}.md"
            with open(doc_path, 'w', encoding='utf-8') as f:
                f.write(f"# {title}\n\n")
                f.write(content)
                if metadata:
                    f.write(f"\n\n---\n\n```json\n{json.dumps(metadata, ensure_ascii=False, indent=2)}\n```")
            
            # 更新索引
            doc_info = {
                "id": doc_id,
                "title": title,
                "path": str(doc_path.relative_to(self.base_path)),
                "created_at": datetime.now().isoformat(),
                "metadata": metadata or {}
            }
            
            # 检查是否已存在(幂等写入)
            existing = next((d for d in self.index["documents"] if d["id"] == doc_id), None)
            if existing:
                existing.update(doc_info)
            else:
                self.index["documents"].append(doc_info)
            
            self._save_index()
            return True
        except Exception as e:
            print(f"[Local] 上传失败: {e}")
            return False
    
    def download_document(self, doc_id: str) -> Optional[Dict]:
        """从本地知识库下载文档"""
        doc_info = next((d for d in self.index["documents"] if d["id"] == doc_id), None)
        if not doc_info:
            return None
        
        doc_path = self.base_path / doc_info["path"]
        if not doc_path.exists():
            return None
        
        with open(doc_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return {
            "id": doc_id,
            "title": doc_info["title"],
            "content": content,
            "metadata": doc_info.get("metadata", {})
        }
    
    def search_documents(self, query: str) -> List[Dict]:
        """搜索本地文档"""
        results = []
        query_lower = query.lower()
        
        for doc in self.index["documents"]:
            if query_lower in doc["title"].lower():
                results.append(doc)
        
        return results
    
    def list_documents(self) -> List[Dict]:
        """列出本地所有文档"""
        return self.index["documents"]
    
    def _generate_doc_id(self, title: str) -> str:
        """生成文档 ID"""
        import hashlib
        return hashlib.md5(title.encode('utf-8')).hexdigest()[:12]


class ObsidianAdapter(BaseKnowledgeAdapter):
    """Obsidian 仓库适配器（Markdown + YAML frontmatter + [[]] 双链）

    文档写入 vault 目录的指定子文件夹，frontmatter 携带元数据可供
    Dataview 等插件检索；metadata 中的 related 列表渲染为 wiki 双链。
    """

    # Windows 文件名非法字符
    _ILLEGAL_FILENAME = re.compile(r'[\\/:*?"<>|\r\n]+')

    def __init__(self, config: Dict):
        super().__init__(config)
        self.vault_path = Path(config.get("vault_path", "knowledge_base_obsidian"))
        self.folder = config.get("folder", "负面舆情监控")
        self.target_dir = self.vault_path / self.folder
        self.target_dir.mkdir(parents=True, exist_ok=True)
        self.index_file = self.target_dir / ".nsindex.json"
        self.index = self._load_index()

    def _load_index(self) -> Dict:
        if self.index_file.exists():
            try:
                with open(self.index_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, OSError):
                pass
        return {"documents": []}

    def _save_index(self):
        with open(self.index_file, "w", encoding="utf-8") as f:
            json.dump(self.index, f, ensure_ascii=False, indent=2)

    def _safe_filename(self, title: str) -> str:
        """清洗为合法文件名（同时用作双链锚点）"""
        cleaned = self._ILLEGAL_FILENAME.sub("_", title).strip(". ")
        return cleaned[:80] or "untitled"

    @staticmethod
    def _render_frontmatter(title: str, metadata: Dict) -> str:
        """渲染 YAML frontmatter（值中的引号与换行做安全处理）"""
        meta = dict(metadata or {})
        meta.setdefault("tags", ["负面舆情"])
        meta.setdefault("source", "negative-sentiment-monitor")
        lines = ["---"]
        lines.append(f'title: "{title}"')
        for k, v in meta.items():
            if isinstance(v, list):
                items = ", ".join(str(x) for x in v)
                lines.append(f"{k}: [{items}]")
            elif isinstance(v, str):
                safe = v.replace('"', "'").replace("\n", " ")
                lines.append(f'{k}: "{safe}"')
            else:
                lines.append(f"{k}: {v}")
        lines.append("---")
        return "\n".join(lines)

    def test_connection(self) -> bool:
        return self.vault_path.exists()

    def upload_document(self, title: str, content: str, metadata: Dict = None) -> bool:
        """上传文档（幂等：同名标题覆盖更新）"""
        try:
            doc_id = self._generate_doc_id(title)
            name = self._safe_filename(title)
            doc_path = self.target_dir / f"{name}.md"

            meta = dict(metadata or {})
            related = meta.get("related") or []
            backlinks = ""
            if related:
                links = " · ".join(f"[[{self._safe_filename(str(r))}]]"
                                   for r in related)
                backlinks = f"\n\n**相关**: {links}\n"

            frontmatter = self._render_frontmatter(title, meta)
            with open(doc_path, "w", encoding="utf-8") as f:
                f.write(f"{frontmatter}\n\n# {title}\n\n{content}{backlinks}")

            doc_info = {
                "id": doc_id,
                "title": title,
                "file": f"{name}.md",
                "path": str(doc_path),
                "updated_at": datetime.now().isoformat(),
                "metadata": meta,
            }
            existing = next((d for d in self.index["documents"]
                             if d["id"] == doc_id), None)
            if existing:
                existing.update(doc_info)
            else:
                self.index["documents"].append(doc_info)
            self._save_index()
            return True
        except Exception as e:
            print(f"[Obsidian] 上传失败: {e}")
            return False

    def download_document(self, doc_id: str) -> Optional[Dict]:
        doc_info = next((d for d in self.index["documents"]
                         if d["id"] == doc_id), None)
        if not doc_info:
            return None
        doc_path = Path(doc_info["path"])
        if not doc_path.exists():
            return None
        with open(doc_path, "r", encoding="utf-8") as f:
            raw = f.read()
        # 剥离 frontmatter 返回正文
        content = raw
        if raw.startswith("---"):
            end = raw.find("\n---", 3)
            if end != -1:
                content = raw[end + 4:].lstrip("\n")
        return {"id": doc_id, "title": doc_info["title"], "content": content}

    def search_documents(self, query: str) -> List[Dict]:
        results = []
        for doc in self.index["documents"]:
            path = Path(doc["path"])
            if not path.exists():
                continue
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
            if (query.lower() in text.lower()
                    or query.lower() in doc["title"].lower()):
                results.append({"id": doc["id"], "title": doc["title"],
                                "path": doc["path"]})
        return results

    def list_documents(self) -> List[Dict]:
        return [{"id": d["id"], "title": d["title"], "file": d["file"]}
                for d in self.index["documents"]]

    def _generate_doc_id(self, title: str) -> str:
        import hashlib
        return hashlib.md5(title.encode("utf-8")).hexdigest()[:12]


class KnowledgeSync:
    """知识库同步管理器"""
    
    def __init__(self, config_path: str = "data/kb_config.json"):
        """初始化同步管理器"""
        self.config_path = Path(config_path)
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config = self._load_config()
        self.adapters = self._init_adapters()
    
    def _load_config(self) -> Dict:
        """加载配置"""
        if self.config_path.exists():
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            "default_adapter": "local",
            "adapters": {
                "local": {"type": "local", "base_path": "knowledge_base"},
                "ima": {"type": "ima", "api_key": ""},
                "dify": {"type": "dify", "api_key": "", "base_url": "", "dataset_id": ""}
            }
        }
    
    def _init_adapters(self) -> Dict[str, BaseKnowledgeAdapter]:
        """初始化适配器"""
        adapters = {}
        
        for name, cfg in self.config.get("adapters", {}).items():
            adapter_type = cfg.get("type")
            
            if adapter_type == "local":
                adapters[name] = LocalKnowledgeAdapter(cfg)
            elif adapter_type == "ima":
                adapters[name] = ImaAdapter(cfg)
            elif adapter_type == "dify":
                adapters[name] = DifyAdapter(cfg)
            elif adapter_type == "obsidian":
                adapters[name] = ObsidianAdapter(cfg)
        
        return adapters
    
    def get_adapter(self, name: str = None) -> Optional[BaseKnowledgeAdapter]:
        """获取适配器"""
        if name is None:
            name = self.config.get("default_adapter", "local")
        return self.adapters.get(name)
    
    def sync_to_cloud(self, local_adapter: str = "local", 
                     cloud_adapter: str = "ima") -> Dict:
        """同步本地知识库到云端
        
        Returns:
            {"success": int, "failed": int, "skipped": int}
        """
        local = self.get_adapter(local_adapter)
        cloud = self.get_adapter(cloud_adapter)
        
        if not local or not cloud:
            return {"success": 0, "failed": 0, "skipped": 0, "error": "适配器未配置"}
        
        # 测试云端连接
        if not cloud.test_connection():
            return {"success": 0, "failed": 0, "skipped": 0, "error": "云端连接失败"}
        
        # 获取本地所有文档
        local_docs = local.list_documents()
        
        # 获取云端所有文档
        cloud_docs = cloud.list_documents()
        cloud_ids = {d.get("id") for d in cloud_docs}
        
        success = 0
        failed = 0
        skipped = 0
        
        for doc in local_docs:
            doc_id = doc["id"]
            
            # 跳过已存在的文档
            if doc_id in cloud_ids:
                skipped += 1
                continue
            
            # 下载本地文档
            doc_data = local.download_document(doc_id)
            if not doc_data:
                failed += 1
                continue
            
            # 上传到云端
            if cloud.upload_document(doc_data["title"], doc_data["content"], doc_data.get("metadata")):
                success += 1
            else:
                failed += 1
        
        return {"success": success, "failed": failed, "skipped": skipped}
    
    def sync_from_cloud(self, cloud_adapter: str = "ima",
                       local_adapter: str = "local") -> Dict:
        """从云端同步到本地
        
        Returns:
            {"success": int, "failed": int, "skipped": int}
        """
        cloud = self.get_adapter(cloud_adapter)
        local = self.get_adapter(local_adapter)
        
        if not cloud or not local:
            return {"success": 0, "failed": 0, "skipped": 0, "error": "适配器未配置"}
        
        # 测试云端连接
        if not cloud.test_connection():
            return {"success": 0, "failed": 0, "skipped": 0, "error": "云端连接失败"}
        
        # 获取云端所有文档
        cloud_docs = cloud.list_documents()
        
        # 获取本地所有文档
        local_docs = local.list_documents()
        local_ids = {d.get("id") for d in local_docs}
        
        success = 0
        failed = 0
        skipped = 0
        
        for doc in cloud_docs:
            doc_id = doc.get("id")
            
            # 跳过已存在的文档
            if doc_id in local_ids:
                skipped += 1
                continue
            
            # 下载云端文档
            doc_data = cloud.download_document(doc_id)
            if not doc_data:
                failed += 1
                continue
            
            # 上传到本地
            if local.upload_document(doc_data["title"], doc_data["content"], doc_data.get("metadata")):
                success += 1
            else:
                failed += 1
        
        return {"success": success, "failed": failed, "skipped": skipped}
    
    def backup_config(self, config_data: Dict, adapter_name: str = None) -> bool:
        """备份配置到知识库"""
        adapter = self.get_adapter(adapter_name)
        if not adapter:
            return False
        
        title = f"监控配置备份_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        content = json.dumps(config_data, ensure_ascii=False, indent=2)
        metadata = {"type": "config_backup", "timestamp": datetime.now().isoformat()}
        
        return adapter.upload_document(title, content, metadata)
    
    def backup_report(self, report_data: Dict, adapter_name: str = None) -> bool:
        """备份报告到知识库"""
        adapter = self.get_adapter(adapter_name)
        if not adapter:
            return False
        
        title = f"扫描报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        content = json.dumps(report_data, ensure_ascii=False, indent=2)
        metadata = {"type": "scan_report", "timestamp": datetime.now().isoformat()}
        
        return adapter.upload_document(title, content, metadata)
    
    def backup_complaint(self, complaint_data: Dict, adapter_name: str = None) -> bool:
        """备份投诉记录到知识库"""
        adapter = self.get_adapter(adapter_name)
        if not adapter:
            return False
        
        title = f"投诉记录_{complaint_data.get('id', 'unknown')}"
        content = json.dumps(complaint_data, ensure_ascii=False, indent=2)
        metadata = {"type": "complaint", "timestamp": datetime.now().isoformat()}
        
        return adapter.upload_document(title, content, metadata)

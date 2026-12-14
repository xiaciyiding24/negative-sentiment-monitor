"""
配置管理器 - 监控对象配置管理
"""
import json
from typing import List, Dict, Optional
from pathlib import Path
from datetime import datetime


class ConfigManager:
    """监控配置管理器"""
    
    def __init__(self, config_path: str = "data/monitors.json"):
        """初始化配置管理器"""
        self.config_path = Path(config_path)
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.monitors = self._load_config()
    
    def _load_config(self) -> List[Dict]:
        """加载配置文件"""
        if self.config_path.exists():
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def _save_config(self):
        """保存配置文件"""
        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(self.monitors, f, ensure_ascii=False, indent=2)
    
    def add_monitor(self, name: str, type: str, keywords: List[str],
                   aliases: List[str] = None, enabled: bool = True) -> Dict:
        """添加监控对象
        
        Args:
            name: 监控对象名称
            type: 类型(company/person/product/keyword)
            keywords: 关键词列表
            aliases: 别名列表
            enabled: 是否启用
        
        Returns:
            新创建的监控对象
        """
        monitor = {
            "id": self._generate_id(),
            "name": name,
            "type": type,
            "keywords": keywords,
            "aliases": aliases or [],
            "enabled": enabled,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
        self.monitors.append(monitor)
        self._save_config()
        return monitor
    
    def update_monitor(self, monitor_id: str, **kwargs) -> Optional[Dict]:
        """更新监控对象"""
        for monitor in self.monitors:
            if monitor["id"] == monitor_id:
                for key, value in kwargs.items():
                    if key in ["name", "type", "keywords", "aliases", "enabled"]:
                        monitor[key] = value
                monitor["updated_at"] = datetime.now().isoformat()
                self._save_config()
                return monitor
        return None
    
    def delete_monitor(self, monitor_id: str) -> bool:
        """删除监控对象"""
        for i, monitor in enumerate(self.monitors):
            if monitor["id"] == monitor_id:
                self.monitors.pop(i)
                self._save_config()
                return True
        return False
    
    def get_monitor(self, monitor_id: str) -> Optional[Dict]:
        """获取单个监控对象"""
        for monitor in self.monitors:
            if monitor["id"] == monitor_id:
                return monitor
        return None
    
    def get_monitors(self, type: str = None, enabled_only: bool = False) -> List[Dict]:
        """获取监控对象列表
        
        Args:
            type: 过滤类型
            enabled_only: 仅返回启用的
        
        Returns:
            监控对象列表
        """
        result = self.monitors
        if type:
            result = [m for m in result if m["type"] == type]
        if enabled_only:
            result = [m for m in result if m.get("enabled", True)]
        return result
    
    def enable_monitor(self, monitor_id: str) -> bool:
        """启用监控对象"""
        monitor = self.get_monitor(monitor_id)
        if monitor:
            monitor["enabled"] = True
            monitor["updated_at"] = datetime.now().isoformat()
            self._save_config()
            return True
        return False
    
    def disable_monitor(self, monitor_id: str) -> bool:
        """禁用监控对象"""
        monitor = self.get_monitor(monitor_id)
        if monitor:
            monitor["enabled"] = False
            monitor["updated_at"] = datetime.now().isoformat()
            self._save_config()
            return True
        return False
    
    def _generate_id(self) -> str:
        """生成唯一 ID"""
        import uuid
        return str(uuid.uuid4())
    
    def export_config(self, export_path: str):
        """导出配置到文件"""
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(self.monitors, f, ensure_ascii=False, indent=2)
    
    def import_config(self, import_path: str):
        """从文件导入配置"""
        with open(import_path, 'r', encoding='utf-8') as f:
            imported = json.load(f)
        # 合并配置,避免重复
        existing_ids = {m["id"] for m in self.monitors}
        for monitor in imported:
            if monitor["id"] not in existing_ids:
                self.monitors.append(monitor)
        self._save_config()
    
    def get_all_keywords(self) -> List[str]:
        """获取所有监控关键词"""
        keywords = set()
        for monitor in self.monitors:
            if monitor.get("enabled", True):
                keywords.update(monitor.get("keywords", []))
                keywords.update(monitor.get("aliases", []))
        return list(keywords)

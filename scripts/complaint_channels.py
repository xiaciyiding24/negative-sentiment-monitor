"""
投诉渠道管理 - 管理各平台投诉渠道
"""
import json
from typing import List, Dict, Optional
from pathlib import Path


class ComplaintChannels:
    """投诉渠道管理器"""
    
    def __init__(self, channels_path: str = "data/complaint_channels.json"):
        """初始化渠道管理器"""
        self.channels_path = Path(channels_path)
        self.channels = self._load_channels()
    
    def _load_channels(self) -> Dict:
        """加载渠道配置"""
        if self.channels_path.exists():
            with open(self.channels_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return self._get_default_channels()
    
    def _get_default_channels(self) -> Dict:
        """获取默认渠道配置"""
        return {
            "cac": {
                "name": "中央网信办举报中心",
                "url": "https://www.12377.cn/",
                "type": "auto",
                "enabled": True,
                "description": "中央网信办(国家互联网信息办公室)违法和不良信息举报中心",
                "required_fields": ["title", "url", "content", "reporter", "phone", "email"],
                "success_rate": 0.85
            },
            "12321": {
                "name": "12321 网络不良信息举报",
                "url": "https://www.12321.cn/",
                "type": "auto",
                "enabled": True,
                "description": "工业和信息化部网络不良与垃圾信息举报受理中心",
                "required_fields": ["title", "url", "content", "reporter"],
                "success_rate": 0.80
            },
            "weibo": {
                "name": "微博侵权投诉",
                "url": "https://service.account.weibo.com/",
                "type": "auto",
                "enabled": True,
                "description": "微博平台侵权投诉通道",
                "required_fields": ["url", "content", "reporter"],
                "success_rate": 0.75
            },
            "wechat": {
                "name": "微信公众号投诉",
                "url": "https://mp.weixin.qq.com/",
                "type": "manual",
                "enabled": True,
                "description": "微信公众号侵权投诉(需登录)",
                "required_fields": ["url", "content"],
                "success_rate": 0.70
            },
            "zhihu": {
                "name": "知乎侵权投诉",
                "url": "https://www.zhihu.com/",
                "type": "manual",
                "enabled": True,
                "description": "知乎平台侵权投诉(需登录)",
                "required_fields": ["url", "content"],
                "success_rate": 0.70
            },
            "xiaohongshu": {
                "name": "小红书侵权投诉",
                "url": "https://www.xiaohongshu.com/",
                "type": "manual",
                "enabled": True,
                "description": "小红书平台侵权投诉(需登录)",
                "required_fields": ["url", "content"],
                "success_rate": 0.65
            },
            "douyin": {
                "name": "抖音侵权投诉",
                "url": "https://www.douyin.com/",
                "type": "manual",
                "enabled": True,
                "description": "抖音平台侵权投诉(需登录)",
                "required_fields": ["url", "content"],
                "success_rate": 0.65
            },
            "kuaishou": {
                "name": "快手侵权投诉",
                "url": "https://www.kuaishou.com/",
                "type": "manual",
                "enabled": True,
                "description": "快手平台侵权投诉(需登录)",
                "required_fields": ["url", "content"],
                "success_rate": 0.65
            },
            "bilibili": {
                "name": "B站侵权投诉",
                "url": "https://www.bilibili.com/",
                "type": "manual",
                "enabled": True,
                "description": "哔哩哔哩平台侵权投诉(需登录)",
                "required_fields": ["url", "content"],
                "success_rate": 0.70
            },
            "toutiao": {
                "name": "今日头条侵权投诉",
                "url": "https://www.toutiao.com/",
                "type": "manual",
                "enabled": True,
                "description": "今日头条平台侵权投诉(需登录)",
                "required_fields": ["url", "content"],
                "success_rate": 0.70
            }
        }
    
    def get_channel(self, channel_id: str) -> Optional[Dict]:
        """获取渠道信息"""
        return self.channels.get(channel_id)
    
    def get_enabled_channels(self, type: str = None) -> List[Dict]:
        """获取启用的渠道
        
        Args:
            type: 渠道类型(auto/manual)
        
        Returns:
            渠道列表
        """
        result = []
        for channel_id, channel in self.channels.items():
            if not channel.get("enabled", True):
                continue
            if type and channel.get("type") != type:
                continue
            channel["id"] = channel_id
            result.append(channel)
        return result
    
    def get_auto_channels(self) -> List[Dict]:
        """获取标记为 auto 的历史渠道配置（不代表已实现自动提交）"""
        return self.get_enabled_channels(type="auto")
    
    def get_manual_channels(self) -> List[Dict]:
        """获取手动投诉渠道"""
        return self.get_enabled_channels(type="manual")
    
    def add_channel(self, channel_id: str, channel_info: Dict):
        """添加渠道"""
        self.channels[channel_id] = channel_info
        self._save_channels()
    
    def update_channel(self, channel_id: str, **kwargs):
        """更新渠道"""
        if channel_id in self.channels:
            self.channels[channel_id].update(kwargs)
            self._save_channels()
    
    def disable_channel(self, channel_id: str):
        """禁用渠道"""
        if channel_id in self.channels:
            self.channels[channel_id]["enabled"] = False
            self._save_channels()
    
    def enable_channel(self, channel_id: str):
        """启用渠道"""
        if channel_id in self.channels:
            self.channels[channel_id]["enabled"] = True
            self._save_channels()
    
    def _save_channels(self):
        """保存渠道配置"""
        with open(self.channels_path, 'w', encoding='utf-8') as f:
            json.dump(self.channels, f, ensure_ascii=False, indent=2)
    
    def get_channel_by_platform(self, platform: str) -> Optional[Dict]:
        """根据平台获取对应投诉渠道"""
        platform_channel_map = {
            "weibo": "weibo",
            "wechat": "wechat",
            "zhihu": "zhihu",
            "xiaohongshu": "xiaohongshu",
            "douyin": "douyin",
            "kuaishou": "kuaishou",
            "bilibili": "bilibili",
            "toutiao": "toutiao"
        }
        
        channel_id = platform_channel_map.get(platform)
        if channel_id:
            return self.get_channel(channel_id)
        return None
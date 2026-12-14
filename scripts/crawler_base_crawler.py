"""
爬虫基类 - 所有平台爬虫的基类
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class BaseCrawler(ABC):
    """爬虫基类"""

    # 渠道真实可用状态元数据：live=在线实装 / degraded=降级模板。
    # 子类可覆盖，供 status/报告/SKILL.md 如实披露，不再虚报可用性。
    capability = {
        "mode": "degraded",
        "channel": None,
        "note": "降级模板，未实装在线通道",
    }

    def __init__(self, config: Dict = None):
        """初始化爬虫"""
        self.config = config or {}
        self.platform_name = self.__class__.__name__.replace("Crawler", "").lower()
        self.timeout = self.config.get("timeout", 30)
        self.max_retries = self.config.get("max_retries", 3)
        self.headers = self.config.get("headers", {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
    
    @abstractmethod
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索内容
        
        Args:
            keyword: 搜索关键词
            max_results: 最大结果数
        
        Returns:
            [{"title": str, "content": str, "url": str, "author": str, "publish_time": str}]
        """
        pass
    
    @abstractmethod
    def test_connection(self) -> bool:
        """测试连接"""
        pass
    
    def parse_content(self, raw_data: Dict) -> Dict:
        """解析内容为标准格式"""
        return {
            "platform": self.platform_name,
            "title": raw_data.get("title", ""),
            "content": raw_data.get("content", ""),
            "url": raw_data.get("url", ""),
            "author": raw_data.get("author", ""),
            "publish_time": raw_data.get("publish_time", datetime.now().isoformat()),
            "crawled_at": datetime.now().isoformat()
        }
    
    def filter_results(self, results: List[Dict], keywords: List[str]) -> List[Dict]:
        """过滤结果(关键词匹配)"""
        filtered = []
        for result in results:
            text = f"{result.get('title', '')} {result.get('content', '')}"
            if any(kw in text for kw in keywords):
                filtered.append(result)
        return filtered
    
    def _make_request(self, url: str, params: Dict = None, method: str = "GET") -> Optional[Dict]:
        """发起 HTTP 请求（带重试机制）
        
        Args:
            url: 请求 URL
            params: 请求参数
            method: 请求方法
            
        Returns:
            响应数据或 None
        """
        try:
            import requests
            
            for attempt in range(self.max_retries):
                try:
                    if method.upper() == "GET":
                        response = requests.get(
                            url, 
                            params=params, 
                            headers=self.headers,
                            timeout=self.timeout
                        )
                    else:
                        response = requests.post(
                            url,
                            json=params,
                            headers=self.headers,
                            timeout=self.timeout
                        )
                    
                    response.raise_for_status()
                    return response.json() if response.content else {}
                    
                except requests.exceptions.RequestException as e:
                    logger.warning(f"请求失败 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                    if attempt < self.max_retries - 1:
                        import time
                        time.sleep(2 ** attempt)  # 指数退避
                    else:
                        logger.error(f"请求最终失败: {url}")
                        return None
                        
        except ImportError:
            logger.error("requests 库未安装，无法发起 HTTP 请求")
            return None
    
    def _safe_extract(self, data: Dict, *keys, default="") -> str:
        """安全提取嵌套字典值
        
        Args:
            data: 数据字典
            *keys: 键路径
            default: 默认值
            
        Returns:
            提取的值
        """
        result = data
        for key in keys:
            if isinstance(result, dict):
                result = result.get(key, default)
            else:
                return default
        return result if result is not None else default

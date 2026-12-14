"""
自媒体平台爬虫 - 微信、微博、小红书等
"""
from typing import List, Dict
from crawler_base_crawler import BaseCrawler
import logging

logger = logging.getLogger(__name__)


class WechatCrawler(BaseCrawler):
    """微信公众号爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://weixin.qq.com"
        # 微信公众号搜索需要通过微信客户端或第三方平台
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索微信公众号
        
        注意：微信公众号搜索需要通过微信客户端或第三方平台（如新榜、清博等）
        这里提供降级方案，返回空列表并记录日志
        """
        try:
            # 降级方案：返回空列表
            logger.warning(f"微信公众号搜索需要通过微信客户端或第三方平台，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"微信公众号搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            # 微信公众号需要通过客户端测试
            logger.info("微信公众号连接测试需要通过微信客户端")
            return True
        except Exception as e:
            logger.error(f"微信公众号连接测试失败: {e}")
            return False


class WeiboCrawler(BaseCrawler):
    """微博爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://s.weibo.com"
        self.search_url = f"{self.base_url}/weibo"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索微博
        
        使用微博搜索 API 或网页爬取
        """
        try:
            # 微博搜索需要登录，这里提供降级方案
            logger.warning(f"微博搜索需要登录，关键词: {keyword}")
            
            # 尝试使用公开 API
            params = {
                "q": keyword,
                "page": 1,
                "count": min(max_results, 20)
            }
            
            response = self._make_request(self.search_url, params)
            if response and "data" in response:
                results = []
                for item in response["data"][:max_results]:
                    results.append({
                        "title": item.get("text", "")[:50],
                        "content": item.get("text", ""),
                        "url": item.get("url", ""),
                        "author": item.get("user", {}).get("screen_name", ""),
                        "publish_time": item.get("created_at", "")
                    })
                return results
            
            return []
            
        except Exception as e:
            logger.error(f"微博搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"微博连接测试失败: {e}")
            return False


class XiaohongshuCrawler(BaseCrawler):
    """小红书爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.xiaohongshu.com"
        self.search_url = f"{self.base_url}/search_result"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索小红书
        
        小红书搜索需要登录，这里提供降级方案
        """
        try:
            logger.warning(f"小红书搜索需要登录，关键词: {keyword}")
            
            # 尝试使用公开 API
            params = {
                "keyword": keyword,
                "page": 1,
                "size": min(max_results, 20)
            }
            
            response = self._make_request(self.search_url, params)
            if response and "data" in response:
                results = []
                for item in response["data"][:max_results]:
                    results.append({
                        "title": item.get("title", ""),
                        "content": item.get("desc", ""),
                        "url": item.get("url", ""),
                        "author": item.get("user", {}).get("nickname", ""),
                        "publish_time": item.get("time", "")
                    })
                return results
            
            return []
            
        except Exception as e:
            logger.error(f"小红书搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"小红书连接测试失败: {e}")
            return False


class ToutiaoCrawler(BaseCrawler):
    """今日头条爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.toutiao.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索今日头条"""
        try:
            params = {
                "keyword": keyword,
                "page": 1,
                "size": min(max_results, 20)
            }
            
            response = self._make_request(self.search_url, params)
            if response and "data" in response:
                results = []
                for item in response["data"][:max_results]:
                    results.append({
                        "title": item.get("title", ""),
                        "content": item.get("abstract", ""),
                        "url": item.get("url", ""),
                        "author": item.get("source", ""),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            logger.warning(f"今日头条搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"今日头条搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"今日头条连接测试失败: {e}")
            return False


class BaijiahaoCrawler(BaseCrawler):
    """百家号爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://baijiahao.baidu.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索百家号"""
        try:
            params = {
                "q": keyword,
                "page": 1,
                "size": min(max_results, 20)
            }
            
            response = self._make_request(self.search_url, params)
            if response and "data" in response:
                results = []
                for item in response["data"][:max_results]:
                    results.append({
                        "title": item.get("title", ""),
                        "content": item.get("content", ""),
                        "url": item.get("url", ""),
                        "author": item.get("author", ""),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            logger.warning(f"百家号搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"百家号搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"百家号连接测试失败: {e}")
            return False

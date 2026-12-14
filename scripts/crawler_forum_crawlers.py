"""
论坛社区爬虫 - 知乎、贴吧、股吧、雪球等
"""
from typing import List, Dict
from crawler_base_crawler import BaseCrawler
import logging

logger = logging.getLogger(__name__)


class ZhihuCrawler(BaseCrawler):
    """知乎爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.zhihu.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索知乎
        
        知乎搜索需要登录，这里提供降级方案
        """
        try:
            logger.warning(f"知乎搜索需要登录，关键词: {keyword}")
            
            # 尝试使用公开 API
            params = {
                "q": keyword,
                "type": "content",
                "offset": 0,
                "limit": min(max_results, 20)
            }
            
            response = self._make_request(self.search_url, params)
            if response and "data" in response:
                results = []
                for item in response["data"][:max_results]:
                    results.append({
                        "title": item.get("title", ""),
                        "content": item.get("content", ""),
                        "url": item.get("url", ""),
                        "author": item.get("author", {}).get("name", ""),
                        "publish_time": item.get("created_time", "")
                    })
                return results
            
            return []
            
        except Exception as e:
            logger.error(f"知乎搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"知乎连接测试失败: {e}")
            return False


class TiebaCrawler(BaseCrawler):
    """百度贴吧爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://tieba.baidu.com"
        self.search_url = f"{self.base_url}/f/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索百度贴吧"""
        try:
            params = {
                "kw": keyword,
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
                        "publish_time": item.get("time", "")
                    })
                return results
            
            logger.warning(f"百度贴吧搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"百度贴吧搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"百度贴吧连接测试失败: {e}")
            return False


class EastmoneyCrawler(BaseCrawler):
    """东方财富股吧爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://guba.eastmoney.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索东方财富股吧"""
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
            
            logger.warning(f"东方财富股吧搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"东方财富股吧搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"东方财富股吧连接测试失败: {e}")
            return False


class XueqiuCrawler(BaseCrawler):
    """雪球爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://xueqiu.com"
        self.search_url = f"{self.base_url}/query/v1/search/status.json"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索雪球
        
        雪球搜索需要登录，这里提供降级方案
        """
        try:
            logger.warning(f"雪球搜索需要登录，关键词: {keyword}")
            
            # 尝试使用公开 API
            params = {
                "q": keyword,
                "count": min(max_results, 20),
                "page": 1
            }
            
            response = self._make_request(self.search_url, params)
            if response and "list" in response:
                results = []
                for item in response["list"][:max_results]:
                    results.append({
                        "title": item.get("title", ""),
                        "content": item.get("text", ""),
                        "url": item.get("target", ""),
                        "author": item.get("user", {}).get("screen_name", ""),
                        "publish_time": item.get("created_at", "")
                    })
                return results
            
            return []
            
        except Exception as e:
            logger.error(f"雪球搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"雪球连接测试失败: {e}")
            return False


# ============================================================
# 以下为扩展论坛/投资社区爬虫 - 降级模式
# ============================================================


class TiantianCrawler(BaseCrawler):
    """天天基金爬虫 - 降级模式
    
    基金讨论论坛，数据源：fund.eastmoney.com
    """
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://fund.eastmoney.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索天天基金讨论"""
        try:
            # 尝试使用搜索 API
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
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"天天基金搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"天天基金搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"天天基金连接测试失败: {e}")
            return False


class TonghuashunCrawler(BaseCrawler):
    """同花顺爬虫 - 降级模式
    
    股票讨论社区，数据源：www.10jqka.com.cn
    """
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.10jqka.com.cn"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索同花顺讨论"""
        try:
            # 尝试使用搜索 API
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
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"同花顺搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"同花顺搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"同花顺连接测试失败: {e}")
            return False


class GeleiCrawler(BaseCrawler):
    """格雷资产/格雷财富爬虫 - 降级模式
    
    财富管理论坛，数据源：www.gelei.com
    """
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.gelei.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索格雷财富论坛"""
        try:
            # 尝试使用搜索 API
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
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"格雷财富搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"格雷财富搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"格雷财富连接测试失败: {e}")
            return False


class HowbuyCrawler(BaseCrawler):
    """好买基金爬虫 - 降级模式
    
    基金论坛，数据源：www.howbuy.com
    """
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.howbuy.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索好买基金论坛"""
        try:
            # 尝试使用搜索 API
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
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"好买基金搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"好买基金搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"好买基金连接测试失败: {e}")
            return False


class CcforumCrawler(BaseCrawler):
    """中国基金报论坛爬虫 - 降级模式
    
    公募基金论坛，数据源：www.ccforum.com.cn
    """
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.ccforum.com.cn"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索中国基金报论坛"""
        try:
            # 尝试使用搜索 API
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
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"中国基金报论坛搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"中国基金报论坛搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"中国基金报论坛连接测试失败: {e}")
            return False


class GelonghuiCrawler(BaseCrawler):
    """格隆汇爬虫 - 降级模式
    
    港股投资社区，数据源：www.gelonghui.com
    """
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.gelonghui.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索格隆汇社区"""
        try:
            # 尝试使用搜索 API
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
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"格隆汇搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"格隆汇搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"格隆汇连接测试失败: {e}")
            return False


class XueqiuMobileCrawler(BaseCrawler):
    """雪球讨论爬虫 - 降级模式
    
    注意：此爬虫使用不同的端点，与 XueqiuCrawler（使用搜索API）独立
    数据源：xueqiu.com/today（今日话题讨论）
    """
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://xueqiu.com"
        self.search_url = f"{self.base_url}/statuses/search.json"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索雪球讨论话题"""
        try:
            # 尝试使用讨论搜索 API（不同于 XueqiuCrawler 的 query/v1 接口）
            params = {
                "q": keyword,
                "count": min(max_results, 20),
                "page": 1,
                "sort": "time",
                "source": "all"
            }
            
            response = self._make_request(self.search_url, params)
            if response and "list" in response:
                results = []
                for item in response["list"][:max_results]:
                    results.append({
                        "title": item.get("title", item.get("description", "")[:50]),
                        "content": item.get("text", item.get("description", "")),
                        "url": item.get("target", ""),
                        "author": item.get("user", {}).get("screen_name", ""),
                        "publish_time": item.get("created_at", "")
                    })
                return results
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"雪球讨论搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"雪球讨论搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(f"{self.base_url}/today")
            return response is not None
        except Exception as e:
            logger.error(f"雪球讨论连接测试失败: {e}")
            return False

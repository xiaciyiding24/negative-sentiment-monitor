"""
权威媒体爬虫 - 新华网、人民网、央视网等
"""
from typing import List, Dict
from crawler_base_crawler import BaseCrawler
import logging

logger = logging.getLogger(__name__)


class XinhuaCrawler(BaseCrawler):
    """新华网爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "http://www.xinhuanet.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索新华网
        
        使用新华网搜索 API 或网页爬取
        """
        try:
            # 尝试使用搜索 API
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
                        "content": item.get("content", ""),
                        "url": item.get("url", ""),
                        "author": item.get("author", "新华网"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"新华网搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"新华网搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"新华网连接测试失败: {e}")
            return False


class PeopleCrawler(BaseCrawler):
    """人民网爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "http://www.people.com.cn"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索人民网"""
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
                        "author": item.get("author", "人民网"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            logger.warning(f"人民网搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"人民网搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"人民网连接测试失败: {e}")
            return False


class CCTVCrawler(BaseCrawler):
    """央视网爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.cctv.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索央视网"""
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
                        "author": item.get("author", "央视网"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            logger.warning(f"央视网搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"央视网搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"央视网连接测试失败: {e}")
            return False


class BeijingNewsCrawler(BaseCrawler):
    """新京报爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.bjnews.com.cn"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索新京报"""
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
                        "author": item.get("author", "新京报"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            logger.warning(f"新京报搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"新京报搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"新京报连接测试失败: {e}")
            return False


class ThePaperCrawler(BaseCrawler):
    """澎湃新闻爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.thepaper.cn"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索澎湃新闻"""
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
                        "author": item.get("author", "澎湃新闻"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            logger.warning(f"澎湃新闻搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"澎湃新闻搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"澎湃新闻连接测试失败: {e}")
            return False


class CSICrawler(BaseCrawler):
    """中国证券报爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.cs.com.cn"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索中国证券报"""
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
                        "author": item.get("author", "中国证券报"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            logger.warning(f"中国证券报搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"中国证券报搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"中国证券报连接测试失败: {e}")
            return False


class SSICrawler(BaseCrawler):
    """上海证券报爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.cnstock.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索上海证券报"""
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
                        "author": item.get("author", "上海证券报"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            logger.warning(f"上海证券报搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"上海证券报搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"上海证券报连接测试失败: {e}")
            return False


class SecuritiesTimesCrawler(BaseCrawler):
    """证券时报爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.stcn.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索证券时报"""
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
                        "author": item.get("author", "证券时报"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            logger.warning(f"证券时报搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"证券时报搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"证券时报连接测试失败: {e}")
            return False


class CaixinCrawler(BaseCrawler):
    """财新网爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.caixin.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索财新网"""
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
                        "author": item.get("author", "财新网"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            logger.warning(f"财新网搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"财新网搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"财新网连接测试失败: {e}")
            return False


class JiemianCrawler(BaseCrawler):
    """界面新闻爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.jiemian.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索界面新闻"""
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
                        "author": item.get("author", "界面新闻"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            logger.warning(f"界面新闻搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"界面新闻搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"界面新闻连接测试失败: {e}")
            return False


# ============================================================
# 以下为扩展媒体爬虫 - 降级模式
# ============================================================


class YicaiCrawler(BaseCrawler):
    """第一财经爬虫 - 降级模式"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.yicai.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索第一财经"""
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
                        "author": item.get("author", "第一财经"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"第一财经搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"第一财经搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"第一财经连接测试失败: {e}")
            return False


class CaixinGlobalCrawler(BaseCrawler):
    """财新英文/财新国际爬虫 - 降级模式"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.caixinglobal.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索财新国际"""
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
                        "author": item.get("author", "财新国际"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"财新国际搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"财新国际搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"财新国际连接测试失败: {e}")
            return False


class EeoCrawler(BaseCrawler):
    """经济观察报爬虫 - 降级模式"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.eeo.com.cn"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索经济观察报"""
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
                        "author": item.get("author", "经济观察报"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"经济观察报搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"经济观察报搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"经济观察报连接测试失败: {e}")
            return False


class C21jingjiCrawler(BaseCrawler):
    """21世纪经济报道爬虫 - 降级模式
    
    注意：类名使用 C21jingjiCrawler 以避免 Python 标识符以数字开头的语法错误
    """
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.21jingji.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索21世纪经济报道"""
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
                        "author": item.get("author", "21世纪经济报道"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"21世纪经济报道搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"21世纪经济报道搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"21世纪经济报道连接测试失败: {e}")
            return False


class NbdCrawler(BaseCrawler):
    """每日经济新闻爬虫 - 降级模式"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.nbd.com.cn"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索每日经济新闻"""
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
                        "author": item.get("author", "每日经济新闻"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"每日经济新闻搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"每日经济新闻搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"每日经济新闻连接测试失败: {e}")
            return False


class CjxCrawler(BaseCrawler):
    """财经网爬虫 - 降级模式"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.caijingmobile.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索财经网"""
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
                        "author": item.get("author", "财经网"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"财经网搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"财经网搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"财经网连接测试失败: {e}")
            return False


class StcnCrawler(BaseCrawler):
    """证券时报网爬虫 - 降级模式
    
    注意：此爬虫与 SecuritiesTimesCrawler 独立，专注于 stcn.com 网站
    """
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.stcn.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索证券时报网"""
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
                        "author": item.get("author", "证券时报网"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"证券时报网搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"证券时报网搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"证券时报网连接测试失败: {e}")
            return False


class HelonewsCrawler(BaseCrawler):
    """和讯网爬虫 - 降级模式"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.hexun.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索和讯网"""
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
                        "author": item.get("author", "和讯网"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"和讯网搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"和讯网搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"和讯网连接测试失败: {e}")
            return False


class SohuNewsCrawler(BaseCrawler):
    """搜狐新闻爬虫 - 降级模式"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://news.sohu.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索搜狐新闻"""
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
                        "author": item.get("author", "搜狐新闻"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"搜狐新闻搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"搜狐新闻搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"搜狐新闻连接测试失败: {e}")
            return False


class NeteaseNewsCrawler(BaseCrawler):
    """网易新闻爬虫 - 降级模式"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://news.163.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索网易新闻"""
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
                        "author": item.get("author", "网易新闻"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"网易新闻搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"网易新闻搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"网易新闻连接测试失败: {e}")
            return False


class SouthcnCrawler(BaseCrawler):
    """南方日报/南方都市报爬虫 - 降级模式"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.southcn.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索南方日报/南方都市报"""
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
                        "author": item.get("author", "南方日报"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"南方日报搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"南方日报搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"南方日报连接测试失败: {e}")
            return False


class CctvFinanceCrawler(BaseCrawler):
    """央视财经爬虫 - 降级模式
    
    注意：此爬虫专注央视财经频道，与 CCTVCrawler（央视网主站）不同
    """
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://jingji.cctv.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索央视财经"""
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
                        "author": item.get("author", "央视财经"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"央视财经搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"央视财经搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"央视财经连接测试失败: {e}")
            return False


class XinhuaFinanceCrawler(BaseCrawler):
    """新华财经爬虫 - 降级模式
    
    注意：此爬虫专注新华网财经频道，与 XinhuaCrawler（新华网主站）不同
    """
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "http://www.xinhuanet.com/fortune"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索新华财经"""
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
                        "author": item.get("author", "新华财经"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"新华财经搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"新华财经搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"新华财经连接测试失败: {e}")
            return False


class IfengCrawler(BaseCrawler):
    """凤凰网爬虫 - 降级模式"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.ifeng.com"
        self.search_url = f"{self.base_url}/search"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索凤凰网"""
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
                        "author": item.get("author", "凤凰网"),
                        "publish_time": item.get("publish_time", "")
                    })
                return results
            
            # 降级方案：返回空列表并记录日志
            logger.warning(f"凤凰网搜索未返回有效数据，关键词: {keyword}")
            return []
            
        except Exception as e:
            logger.error(f"凤凰网搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"凤凰网连接测试失败: {e}")
            return False

"""
AI 问答平台爬虫 - 豆包、DeepSeek、Kimi 等
"""
from typing import List, Dict
from crawler_base_crawler import BaseCrawler
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class DoubaoCrawler(BaseCrawler):
    """豆包爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.doubao.com"
        self.api_url = f"{self.base_url}/api/chat"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索豆包
        
        豆包是 AI 问答平台，通过提问获取信息
        """
        try:
            # 构造提问
            question = f"请搜索关于'{keyword}'的最新信息和舆情"
            answer = self.ask_question(question)
            
            if answer and "answer" in answer:
                return [{
                    "title": f"豆包问答: {keyword}",
                    "content": answer["answer"],
                    "url": f"{self.base_url}/chat",
                    "author": "豆包",
                    "publish_time": ""
                }]
            
            return []
            
        except Exception as e:
            logger.error(f"豆包搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"豆包连接测试失败: {e}")
            return False
    
    def ask_question(self, question: str) -> Dict:
        """模拟人工提问
        
        Args:
            question: 问题内容
            
        Returns:
            {"question": str, "answer": str}
        """
        try:
            # 尝试调用豆包 API
            payload = {
                "question": question,
                "timestamp": int(datetime.now().timestamp())
            }
            
            response = self._make_request(self.api_url, payload, method="POST")
            if response and "answer" in response:
                return {
                    "question": question,
                    "answer": response["answer"]
                }
            
            # 降级方案：返回空答案
            logger.warning(f"豆包 API 未返回有效答案，问题: {question}")
            return {"question": question, "answer": ""}
            
        except Exception as e:
            logger.error(f"豆包提问失败: {e}")
            return {"question": question, "answer": ""}


class DeepSeekCrawler(BaseCrawler):
    """DeepSeek 爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://www.deepseek.com"
        self.api_url = f"{self.base_url}/api/chat"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索 DeepSeek"""
        try:
            question = f"请搜索关于'{keyword}'的最新信息和舆情"
            answer = self.ask_question(question)
            
            if answer and "answer" in answer:
                return [{
                    "title": f"DeepSeek 问答: {keyword}",
                    "content": answer["answer"],
                    "url": f"{self.base_url}/chat",
                    "author": "DeepSeek",
                    "publish_time": ""
                }]
            
            return []
            
        except Exception as e:
            logger.error(f"DeepSeek 搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"DeepSeek 连接测试失败: {e}")
            return False
    
    def ask_question(self, question: str) -> Dict:
        """模拟人工提问"""
        try:
            payload = {
                "question": question,
                "timestamp": int(datetime.now().timestamp())
            }
            
            response = self._make_request(self.api_url, payload, method="POST")
            if response and "answer" in response:
                return {
                    "question": question,
                    "answer": response["answer"]
                }
            
            logger.warning(f"DeepSeek API 未返回有效答案，问题: {question}")
            return {"question": question, "answer": ""}
            
        except Exception as e:
            logger.error(f"DeepSeek 提问失败: {e}")
            return {"question": question, "answer": ""}


class KimiCrawler(BaseCrawler):
    """Kimi 爬虫"""
    
    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.base_url = "https://kimi.moonshot.cn"
        self.api_url = f"{self.base_url}/api/chat"
    
    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        """搜索 Kimi"""
        try:
            question = f"请搜索关于'{keyword}'的最新信息和舆情"
            answer = self.ask_question(question)
            
            if answer and "answer" in answer:
                return [{
                    "title": f"Kimi 问答: {keyword}",
                    "content": answer["answer"],
                    "url": f"{self.base_url}/chat",
                    "author": "Kimi",
                    "publish_time": ""
                }]
            
            return []
            
        except Exception as e:
            logger.error(f"Kimi 搜索失败: {e}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = self._make_request(self.base_url)
            return response is not None
        except Exception as e:
            logger.error(f"Kimi 连接测试失败: {e}")
            return False
    
    def ask_question(self, question: str) -> Dict:
        """模拟人工提问"""
        try:
            payload = {
                "question": question,
                "timestamp": int(datetime.now().timestamp())
            }
            
            response = self._make_request(self.api_url, payload, method="POST")
            if response and "answer" in response:
                return {
                    "question": question,
                    "answer": response["answer"]
                }
            
            logger.warning(f"Kimi API 未返回有效答案，问题: {question}")
            return {"question": question, "answer": ""}
            
        except Exception as e:
            logger.error(f"Kimi 提问失败: {e}")
            return {"question": question, "answer": ""}

"""
统一搜索引擎 - 整合所有平台爬虫
v3.0.0: 45 个已注册采集位（4 条在线通道；其余 41 个为 degraded 模板）
"""
from typing import List, Dict, Optional
from crawler_media_crawlers import (
    XinhuaCrawler, PeopleCrawler, CCTVCrawler, BeijingNewsCrawler,
    ThePaperCrawler, CSICrawler, SSICrawler, SecuritiesTimesCrawler,
    CaixinCrawler, JiemianCrawler,
    # v3.0 新增权威媒体
    YicaiCrawler, CaixinGlobalCrawler, EeoCrawler, C21jingjiCrawler,
    NbdCrawler, CjxCrawler, StcnCrawler, HelonewsCrawler,
    SohuNewsCrawler, NeteaseNewsCrawler, SouthcnCrawler,
    CctvFinanceCrawler, XinhuaFinanceCrawler, IfengCrawler
)
from crawler_social_crawlers import (
    WechatCrawler, WeiboCrawler, XiaohongshuCrawler, ToutiaoCrawler, BaijiahaoCrawler
)
from crawler_ai_crawlers import DoubaoCrawler, DeepSeekCrawler, KimiCrawler
from crawler_forum_crawlers import (
    ZhihuCrawler, TiebaCrawler, EastmoneyCrawler, XueqiuCrawler,
    # v3.0 新增投资论坛
    TiantianCrawler, TonghuashunCrawler, GeleiCrawler,
    HowbuyCrawler, CcforumCrawler, GelonghuiCrawler, XueqiuMobileCrawler
)

try:
    from crawler_live_channels import (
        SogouWechatChannel, BaiduNewsChannel,
        EastmoneyLiveChannel, SinaFinanceChannel,
    )
    _LIVE_OVERRIDES = {
        "wechat": SogouWechatChannel,
        "eastmoney": EastmoneyLiveChannel,
    }
    _LIVE_EXTRA = {
        "baidu_news": BaiduNewsChannel,
        "sina_finance": SinaFinanceChannel,
    }
    _HAS_LIVE_CHANNELS = True
except ImportError:
    _LIVE_OVERRIDES = {}
    _LIVE_EXTRA = {}
    _HAS_LIVE_CHANNELS = False


class SearchEngine:
    """统一搜索引擎"""

    # 平台分类 v3.0
    PLATFORM_CATEGORIES = {
        "media": [
            "xinhua", "people", "cctv", "beijingnews", "thepaper",
            "csi", "ssi", "securitiestimes", "caixin", "jiemian",
            # v3.0 新增权威媒体
            "yicai", "caixinglobal", "eeo", "21jingji",
            "nbd", "cjx", "stcn", "hexun",
            "sohu", "netease", "southcn",
            "cctv_finance", "xinhua_finance", "ifeng"
        ],
        "forum": [
            "zhihu", "tieba", "eastmoney", "xueqiu",
            # v3.0 新增投资论坛
            "tiantian", "tonghuashun", "gelei",
            "howbuy", "ccforum", "gelonghui", "xueqiu_mobile"
        ],
        "social": ["wechat", "weibo", "xiaohongshu", "toutiao", "baijiahao"],
        "ai": ["doubao", "deepseek", "kimi"],
        "finance": ["baidu_news", "sina_finance"],
    }
    
    def __init__(self, config: Dict = None):
        """初始化搜索引擎"""
        self.config = config or {}
        self.crawlers = self._init_crawlers()
    
    def _init_crawlers(self) -> Dict:
        """初始化所有爬虫（在线实装通道优先覆盖降级模板）"""
        crawlers = {
            # === 权威媒体 ===
            "xinhua": XinhuaCrawler(self.config.get("xinhua", {})),
            "people": PeopleCrawler(self.config.get("people", {})),
            "cctv": CCTVCrawler(self.config.get("cctv", {})),
            "beijingnews": BeijingNewsCrawler(self.config.get("beijingnews", {})),
            "thepaper": ThePaperCrawler(self.config.get("thepaper", {})),
            "csi": CSICrawler(self.config.get("csi", {})),
            "ssi": SSICrawler(self.config.get("ssi", {})),
            "securitiestimes": SecuritiesTimesCrawler(self.config.get("securitiestimes", {})),
            "caixin": CaixinCrawler(self.config.get("caixin", {})),
            "jiemian": JiemianCrawler(self.config.get("jiemian", {})),

            # v3.0 新增权威媒体
            "yicai": YicaiCrawler(self.config.get("yicai", {})),
            "caixinglobal": CaixinGlobalCrawler(self.config.get("caixinglobal", {})),
            "eeo": EeoCrawler(self.config.get("eeo", {})),
            "21jingji": C21jingjiCrawler(self.config.get("21jingji", {})),
            "nbd": NbdCrawler(self.config.get("nbd", {})),
            "cjx": CjxCrawler(self.config.get("cjx", {})),
            "stcn": StcnCrawler(self.config.get("stcn", {})),
            "hexun": HelonewsCrawler(self.config.get("hexun", {})),
            "sohu": SohuNewsCrawler(self.config.get("sohu", {})),
            "netease": NeteaseNewsCrawler(self.config.get("netease", {})),
            "southcn": SouthcnCrawler(self.config.get("southcn", {})),
            "cctv_finance": CctvFinanceCrawler(self.config.get("cctv_finance", {})),
            "xinhua_finance": XinhuaFinanceCrawler(self.config.get("xinhua_finance", {})),
            "ifeng": IfengCrawler(self.config.get("ifeng", {})),

            # === 社交平台 ===
            "wechat": WechatCrawler(self.config.get("wechat", {})),
            "weibo": WeiboCrawler(self.config.get("weibo", {})),
            "xiaohongshu": XiaohongshuCrawler(self.config.get("xiaohongshu", {})),
            "toutiao": ToutiaoCrawler(self.config.get("toutiao", {})),
            "baijiahao": BaijiahaoCrawler(self.config.get("baijiahao", {})),

            # === AI 问答平台 ===
            "doubao": DoubaoCrawler(self.config.get("doubao", {})),
            "deepseek": DeepSeekCrawler(self.config.get("deepseek", {})),
            "kimi": KimiCrawler(self.config.get("kimi", {})),

            # === 论坛社区 ===
            "zhihu": ZhihuCrawler(self.config.get("zhihu", {})),
            "tieba": TiebaCrawler(self.config.get("tieba", {})),
            "eastmoney": EastmoneyCrawler(self.config.get("eastmoney", {})),
            "xueqiu": XueqiuCrawler(self.config.get("xueqiu", {})),

            # v3.0 新增投资论坛
            "tiantian": TiantianCrawler(self.config.get("tiantian", {})),
            "tonghuashun": TonghuashunCrawler(self.config.get("tonghuashun", {})),
            "gelei": GeleiCrawler(self.config.get("gelei", {})),
            "howbuy": HowbuyCrawler(self.config.get("howbuy", {})),
            "ccforum": CcforumCrawler(self.config.get("ccforum", {})),
            "gelonghui": GelonghuiCrawler(self.config.get("gelonghui", {})),
            "xueqiu_mobile": XueqiuMobileCrawler(self.config.get("xueqiu_mobile", {})),
        }
        if _HAS_LIVE_CHANNELS:
            for name, channel_cls in _LIVE_OVERRIDES.items():
                crawlers[name] = channel_cls(self.config.get(name, {}))
            for name, channel_cls in _LIVE_EXTRA.items():
                crawlers[name] = channel_cls(self.config.get(name, {}))
        return crawlers

    def get_capabilities(self) -> Dict[str, Dict]:
        """全部平台真实可用状态（live=在线实装 / degraded=降级模板）"""
        return {
            name: dict(getattr(crawler, "capability",
                               {"mode": "degraded", "channel": None,
                                "note": "降级模板"}))
            for name, crawler in self.crawlers.items()
        }
    
    def search_all(self, keyword: str, max_results: int = 50) -> Dict[str, List[Dict]]:
        """搜索所有平台"""
        results = {}
        for platform, crawler in self.crawlers.items():
            try:
                platform_results = crawler.search(keyword, max_results)
                results[platform] = platform_results
            except Exception as e:
                print(f"[{platform}] 搜索失败: {e}")
                results[platform] = []
        return results
    
    def search_by_category(self, keyword: str, category: str,
                          max_results: int = 50) -> Dict[str, List[Dict]]:
        """按分类搜索"""
        platforms = self.PLATFORM_CATEGORIES.get(category, [])
        results = {}
        for platform in platforms:
            crawler = self.crawlers.get(platform)
            if not crawler:
                continue
            try:
                platform_results = crawler.search(keyword, max_results)
                results[platform] = platform_results
            except Exception as e:
                print(f"[{platform}] 搜索失败: {e}")
                results[platform] = []
        return results
    
    def search_platforms(self, keyword: str, platforms: List[str],
                        max_results: int = 50) -> Dict[str, List[Dict]]:
        """搜索指定平台"""
        results = {}
        for platform in platforms:
            crawler = self.crawlers.get(platform)
            if not crawler:
                print(f"[警告] 平台 {platform} 未配置")
                continue
            try:
                platform_results = crawler.search(keyword, max_results)
                results[platform] = platform_results
            except Exception as e:
                print(f"[{platform}] 搜索失败: {e}")
                results[platform] = []
        return results
    
    def test_all_connections(self) -> Dict[str, bool]:
        """测试所有平台连接"""
        results = {}
        for platform, crawler in self.crawlers.items():
            try:
                results[platform] = crawler.test_connection()
            except Exception as e:
                print(f"[{platform}] 连接测试失败: {e}")
                results[platform] = False
        return results
    
    def get_available_platforms(self) -> List[str]:
        """获取可用平台列表"""
        return list(self.crawlers.keys())
    
    def get_platform_category(self, platform: str) -> Optional[str]:
        """获取平台分类"""
        for category, platforms in self.PLATFORM_CATEGORIES.items():
            if platform in platforms:
                return category
        return None
    
    def get_platform_count(self) -> Dict[str, int]:
        """获取各分类平台数量"""
        return {
            category: len(platforms)
            for category, platforms in self.PLATFORM_CATEGORIES.items()
        }
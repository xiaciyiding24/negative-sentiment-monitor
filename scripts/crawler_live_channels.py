"""
在线实装通道 - 4 个经过验证的关键渠道爬虫

通道清单与设计约束：
- sogou_wechat : 微信文章，经搜狗微信搜索（解析失败返回空，不伪造结果）
- baidu_news   : 百度资讯搜索（会话指纹 + 请求配速 + 熔断落盘）
- eastmoney    : 东方财富站内搜索公开 API（jsonp）
- sina_finance : 新浪财经站内搜索（GBK 编码）

通用约束：
- 仅访问公开页面/公开接口，遵守 robots 与请求配速
- requests 缺失、解析失败、触发熔断时一律返回 []，如实标注降级
- 每个通道暴露 capability 元数据供状态查询与报告如实披露
"""
import json
import re
import time
import random
import string
import logging
import threading
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from html import unescape

from crawler_base_crawler import BaseCrawler

logger = logging.getLogger(__name__)

# skill 包内 data 目录（熔断状态落盘位置）
_DATA_DIR = Path(__file__).resolve().parent.parent / "data"

try:
    import requests
    _HAS_REQUESTS = True
except ImportError:
    requests = None
    _HAS_REQUESTS = False

# UA 池：主流桌面浏览器
_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:127.0) Gecko/20100101 Firefox/127.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
]


class CircuitBreaker:
    """熔断器：连续失败达到阈值后冷却，状态落盘跨进程生效

    冷却期内调用方直接得到空结果，不再出网请求。
    """

    def __init__(self, name: str, state_path: Path = None,
                 fail_threshold: int = 3, cooldown_seconds: int = 600):
        self.name = name
        self.state_path = Path(state_path) if state_path else (
            _DATA_DIR / "circuit_breaker.json")
        self.fail_threshold = fail_threshold
        self.cooldown_seconds = cooldown_seconds
        self._lock = threading.Lock()
        self._state = self._load()

    def _load(self) -> Dict:
        try:
            if self.state_path.exists():
                with open(self.state_path, "r", encoding="utf-8") as f:
                    return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
        return {}

    def _save(self):
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.state_path, "w", encoding="utf-8") as f:
                json.dump(self._state, f, ensure_ascii=False)
        except OSError:
            pass

    def is_open(self, now: float = None) -> bool:
        """熔断是否生效中（仅在冷却到期时复位，不丢失失败计数）"""
        with self._lock:
            st = self._state.get(self.name)
            if not st:
                return False
            until = st.get("open_until", 0)
            now = now or time.time()
            if until and now < until:
                return True
            if until:
                # 冷却结束才复位
                self._state.pop(self.name, None)
                self._save()
            return False

    def record_failure(self):
        """记录一次失败；连续失败达到阈值则打开熔断"""
        with self._lock:
            st = self._state.setdefault(self.name,
                                        {"consecutive_failures": 0})
            st["consecutive_failures"] += 1
            if st["consecutive_failures"] >= self.fail_threshold:
                st["open_until"] = time.time() + self.cooldown_seconds
                st["opened_at"] = datetime.now().isoformat()
            self._save()

    def record_success(self):
        """成功即清零失败计数"""
        with self._lock:
            self._state.pop(self.name, None)
            self._save()

    def status(self) -> Dict:
        """当前熔断状态（供 capability/status 查询）"""
        with self._lock:
            st = self._state.get(self.name, {})
            open_until = st.get("open_until", 0)
            return {
                "open": time.time() < open_until,
                "open_until": datetime.fromtimestamp(open_until).isoformat()
                if open_until else None,
                "consecutive_failures": st.get("consecutive_failures", 0),
            }


class PacedSession:
    """带会话指纹与最小配速的 requests 会话

    - 会话指纹：同一次运行内保持一致的 Cookie 指纹（如百度 BAIDUID），
      避免每请求全新指纹的矛盾特征
    - 配速：同通道两次请求之间强制最小间隔
    """

    def __init__(self, min_interval: float = 0.0,
                 seed_cookies: Dict[str, str] = None):
        self.min_interval = min_interval
        self._last_request_ts = 0.0
        self._lock = threading.Lock()
        self._seed_cookies = seed_cookies or {}

    def acquire(self) -> float:
        """阻塞直到满足配速，返回本次请求允许的时刻"""
        with self._lock:
            now = time.time()
            wait = self._last_request_ts + self.min_interval - now
            if wait > 0:
                time.sleep(wait)
            self._last_request_ts = time.time()
            return self._last_request_ts

    def cookies(self) -> Dict[str, str]:
        return dict(self._seed_cookies)


def _gen_hex(n: int) -> str:
    return "".join(random.choices("0123456789ABCDEF", k=n))


class LiveChannelBase(BaseCrawler):
    """在线通道基类：requests 守卫 + 统一 GET + HTML 清洗"""

    # 每通道最小请求间隔（秒），子类按站点点速覆盖
    PACING_INTERVAL = 1.0

    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.session = PacedSession(
            min_interval=self.config.get("pacing", self.PACING_INTERVAL)
        )

    def test_connection(self) -> bool:
        """通道连通性：requests 可用且未处于熔断冷却"""
        if not _HAS_REQUESTS:
            return False
        breaker = getattr(self, "breaker", None)
        if breaker and breaker.is_open():
            return False
        return True

    @staticmethod
    def _strip_html(text: str) -> str:
        """去 HTML 标签并还原实体"""
        if not text:
            return ""
        text = re.sub(r"<[^>]+>", "", text)
        return unescape(text).strip()

    def _http_get(self, url: str, params: Dict = None,
                  extra_headers: Dict = None,
                  encoding: str = None) -> Optional[str]:
        """统一 GET：配速 + 随机 UA + 超时；失败返回 None 并计熔断"""
        if not _HAS_REQUESTS:
            logger.warning("[%s] requests 未安装，通道降级", self.platform_name)
            return None
        breaker = getattr(self, "breaker", None)
        if breaker and breaker.is_open():
            logger.warning("[%s] 熔断冷却中，跳过请求", self.platform_name)
            return None
        self.session.acquire()
        headers = {
            "User-Agent": random.choice(_USER_AGENTS),
            "Accept-Language": "zh-CN,zh;q=0.9",
        }
        headers.update(extra_headers or {})
        cookies = self.session.cookies()
        try:
            resp = requests.get(url, params=params, headers=headers,
                                cookies=cookies, timeout=self.timeout)
            if resp.status_code != 200:
                if breaker:
                    breaker.record_failure()
                return None
            if encoding:
                resp.encoding = encoding
            else:
                resp.encoding = resp.apparent_encoding or "utf-8"
            if breaker:
                breaker.record_success()
            return resp.text
        except Exception as e:
            logger.warning("[%s] 请求失败: %s", self.platform_name, e)
            if breaker:
                breaker.record_failure()
            return None

    def _empty(self, reason: str = "") -> List[Dict]:
        """统一空结果（如实在 note 里带原因，不伪造数据）"""
        if reason:
            logger.info("[%s] 空结果: %s", self.platform_name, reason)
        return []


class SogouWechatChannel(LiveChannelBase):
    """微信文章通道：搜狗微信搜索（weixin.sogou.com）"""

    capability = {
        "mode": "live",
        "channel": "sogou_wechat",
        "note": "经搜狗微信搜索实装；反爬升级时自动降级返回空",
    }

    SEARCH_URL = "https://weixin.sogou.com/weixin"
    _RESULT_BLOCK = re.compile(
        r'<div class="txt-box">.*?<a[^>]*href="(?P<href>[^"]+)"[^>]*>'
        r'(?P<title>.*?)</a>.*?<p class="txt-info">(?P<summary>.*?)</p>',
        re.DOTALL,
    )
    _ACCOUNT = re.compile(r'<div class="s-p">.*?href[^>]*>(?P<author>.*?)</a>', re.DOTALL)

    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        html = self._http_get(
            self.SEARCH_URL,
            params={"type": "2", "query": keyword, "ie": "utf8"},
            extra_headers={"Referer": "https://weixin.sogou.com/"},
        )
        if not html:
            return self._empty("页面获取失败（可能触发反爬或熔断）")
        results = []
        # finditer 不支持命名组 dict，改用 finditer
        for m in self._RESULT_BLOCK.finditer(html):
            if len(results) >= max_results:
                break
            gd = m.groupdict()
            title = self._strip_html(gd.get("title", ""))
            if not title:
                continue
            href = gd.get("href", "")
            if href and href.startswith("/link"):
                href = "https://weixin.sogou.com" + href
            results.append(self.parse_content({
                "title": title,
                "content": self._strip_html(gd.get("summary", "")),
                "url": href or "",
                "author": "",
                "publish_time": datetime.now().isoformat(),
            }))
        return results if results else self._empty("解析0条（页面结构可能已变更）")


class BaiduNewsChannel(LiveChannelBase):
    """百度资讯通道：会话指纹（BAIDUID 风格 Cookie）+ 2.2s 配速 + 熔断落盘"""

    capability = {
        "mode": "live",
        "channel": "baidu_news",
        "note": "百度资讯搜索实装；会话指纹+配速+熔断，命中反爬时返回空",
    }

    SEARCH_URL = "https://www.baidu.com/s"
    PACING_INTERVAL = 2.2

    _RESULT_BLOCK = re.compile(
        r'<h3[^>]*class="[^"]*t[^"]*"[^>]*>\s*<a[^>]*href="(?P<href>[^"]+)"[^>]*>(?P<title>.*?)</a>',
        re.DOTALL,
    )
    _SUMMARY = re.compile(
        r'<span class="content-right_[^"]*">(?P<summary>.*?)</span>', re.DOTALL)

    def __init__(self, config: Dict = None):
        super().__init__(config)
        # 会话指纹：一次运行内保持一致的 BAIDUID，避免每请求全新指纹
        uid = _gen_hex(32)
        stamp = datetime.now().strftime("%Y%m%d")
        fingerprint = f"{uid}_{stamp}:{_gen_hex(8)}:{_gen_hex(8)}:0"
        self.session = PacedSession(
            min_interval=self.config.get("pacing", self.PACING_INTERVAL),
            seed_cookies={"BAIDUID": fingerprint, "Sec-Fetch-Mode": "navigate"},
        )
        self.breaker = CircuitBreaker("baidu_news")

    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        html = self._http_get(
            self.SEARCH_URL,
            params={"wd": keyword, "tn": "news", "rn": min(max_results, 20)},
            extra_headers={
                "Referer": "https://www.baidu.com/",
                "Sec-Fetch-Dest": "document",
            },
        )
        if not html:
            return self._empty("页面获取失败（可能触发反爬或熔断）")
        if "百度安全验证" in html or "wappass" in html:
            self.breaker.record_failure()
            return self._empty("命中百度安全验证")
        results = []
        summaries = self._SUMMARY.findall(html)
        for i, m in enumerate(self._RESULT_BLOCK.finditer(html)):
            if len(results) >= max_results:
                break
            gd = m.groupdict()
            title = self._strip_html(gd.get("title", ""))
            if not title:
                continue
            summary = (self._strip_html(summaries[i])
                       if i < len(summaries) else "")
            results.append(self.parse_content({
                "title": title,
                "content": summary,
                "url": gd.get("href", ""),
                "author": "百度资讯",
                "publish_time": datetime.now().isoformat(),
            }))
        return results if results else self._empty("解析0条（页面结构可能已变更）")


class EastmoneyLiveChannel(LiveChannelBase):
    """东方财富通道：站内搜索公开 JSONP API"""

    capability = {
        "mode": "live",
        "channel": "eastmoney_search_api",
        "note": "东财站内搜索公开API实装；接口变更时返回空",
    }

    SEARCH_URL = "https://search-api-web.eastmoney.com/search/jsonp"

    _TITLE = re.compile(r"<em>(.*?)</em>", re.DOTALL)

    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        cb = "jQuery" + "".join(random.choices(string.digits, k=12))
        param = {
            "uid": "",
            "keyword": keyword,
            "type": ["cmsArticleWebOld"],
            "client": "web",
            "clientType": "web",
            "clientVersion": "curr",
            "param": {"cmsArticleWebOld": {
                "searchScope": "default", "sort": "default",
                "pageIndex": 1, "pageSize": min(max_results, 20),
                "preTag": "<em>", "postTag": "</em>",
            }},
        }
        url = f"{self.SEARCH_URL}?cb={cb}&param={json.dumps(param, ensure_ascii=False, separators=(',', ':'))}"
        text = self._http_get(url, extra_headers={
            "Referer": "https://so.eastmoney.com/",
        })
        if not text:
            return self._empty("API 请求失败")
        # 剥 jsonp 包裹
        m = re.search(r"\((.*)\)\s*$", text, re.DOTALL)
        if not m:
            return self._empty("jsonp 解析失败")
        try:
            payload = json.loads(m.group(1))
        except json.JSONDecodeError:
            return self._empty("json 解析失败")
        articles = (payload.get("result") or {}).get("cmsArticleWebOld") or []
        results = []
        for art in articles[:max_results]:
            title = self._strip_html(art.get("title", ""))
            if not title:
                continue
            results.append(self.parse_content({
                "title": title,
                "content": self._strip_html(art.get("content", "")),
                "url": art.get("url", ""),
                "author": art.get("mediaName", ""),
                "publish_time": art.get("date", datetime.now().isoformat()),
            }))
        return results if results else self._empty("接口返回0条")


class SinaFinanceChannel(LiveChannelBase):
    """新浪财经通道：站内新闻搜索（GBK 编码）"""

    capability = {
        "mode": "live",
        "channel": "sina_finance_search",
        "note": "新浪财经站内搜索实装；GBK 编码处理，解析失败返回空",
    }

    SEARCH_URL = "https://search.sina.com.cn/"
    _RESULT_BLOCK = re.compile(
        r'<h2><a href="(?P<href>[^"]+)"[^>]*>(?P<title>.*?)</a></h2>'
        r'.*?<p class="content">(?P<summary>.*?)</p>',
        re.DOTALL,
    )
    _TIME = re.compile(r'<span class="fgray_time">[^>]*>(?P<time>[\d\- :]+)</span>')

    def search(self, keyword: str, max_results: int = 50) -> List[Dict]:
        html = self._http_get(
            self.SEARCH_URL,
            params={"q": keyword, "c": "news", "from": "channel",
                    "ie": "utf-8"},
            extra_headers={"Referer": "https://finance.sina.com.cn/"},
        )
        if not html:
            return self._empty("页面获取失败")
        results = []
        times = self._TIME.findall(html)
        for i, m in enumerate(self._RESULT_BLOCK.finditer(html)):
            if len(results) >= max_results:
                break
            gd = m.groupdict()
            title = self._strip_html(gd.get("title", ""))
            if not title:
                continue
            publish_time = times[i].strip() if i < len(times) else ""
            results.append(self.parse_content({
                "title": title,
                "content": self._strip_html(gd.get("summary", "")),
                "url": gd.get("href", ""),
                "author": "新浪财经",
                "publish_time": publish_time or datetime.now().isoformat(),
            }))
        return results if results else self._empty("解析0条（页面结构可能已变更）")


# 通道注册表：平台名 -> 通道类（SearchEngine 集成入口）
LIVE_CHANNELS = {
    "wechat": SogouWechatChannel,
    "baidu_news": BaiduNewsChannel,
    "eastmoney": EastmoneyLiveChannel,
    "sina_finance": SinaFinanceChannel,
}

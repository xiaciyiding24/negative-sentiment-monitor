"""
crawler_live_channels 测试 - mock HTML 解析 / 会话指纹 / 熔断器 / 配速
全部不出网：_http_get 打桩
"""
import os
import sys
import tempfile
import time
import unittest
import json as jsonlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from crawler_live_channels import (
    SogouWechatChannel, BaiduNewsChannel, EastmoneyLiveChannel,
    SinaFinanceChannel, CircuitBreaker, PacedSession,
    LIVE_CHANNELS, _USER_AGENTS,
)

SOGU_HTML = """
<div class="news-list">
<li><div class="txt-box">
  <a href="/link?url=x1">某公司<em>被曝</em>虚假宣传</a>
  <p class="txt-info">多人投诉退款难，涉嫌<em>欺诈</em>消费者</p>
</div></li>
<li><div class="txt-box">
  <a href="/link?url=x2">第二篇标题</a>
  <p class="txt-info">第二篇摘要</p>
</div></li>
</div>
"""

BAIDU_HTML = """
<h3 class="t"><a href="http://x.com/1">品牌<em>危机</em>报道</a></h3>
<span class="content-right_2gnRc">内容涉嫌<em>欺诈</em>需要关注</span>
<h3 class="t"><a href="http://x.com/2">第二篇<em>报道</em></a></h3>
<span class="content-right_2gnRc">第二篇摘要</span>
"""

SINA_HTML = """
<h2><a href="https://finance.sina.com.cn/a/1">新浪<em>曝光</em>标题</a></h2>
<p class="content">新浪摘要<em>内容</em></p>
<span class="fgray_time">2026-09-10 10:00:00</span>
"""


def _patch_get(cls, payload):
    cls._http_get = lambda self, *a, **k: payload


class TestSogouWechatChannel(unittest.TestCase):
    """搜狗微信通道"""

    def setUp(self):
        self.ch = SogouWechatChannel({})
        _patch_get(SogouWechatChannel, SOGU_HTML)

    def tearDown(self):
        try:

            del SogouWechatChannel._http_get

        except AttributeError:

            pass

    def test_parse_results(self):
        out = self.ch.search("某公司")
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0]["title"], "某公司被曝虚假宣传")
        self.assertIn("欺诈", out[0]["content"])

    def test_relative_link_resolved(self):
        out = self.ch.search("词")
        self.assertTrue(out[0]["url"].startswith("https://weixin.sogou.com"))

    def test_capability_live(self):
        self.assertEqual(self.ch.capability["mode"], "live")

    def test_none_html_returns_empty(self):
        _patch_get(SogouWechatChannel, None)
        try:
            self.assertEqual(self.ch.search("词"), [])
        finally:
            try:

                del SogouWechatChannel._http_get

            except AttributeError:

                pass


class TestBaiduNewsChannel(unittest.TestCase):
    """百度资讯通道"""

    def setUp(self):
        self.ch = BaiduNewsChannel({})
        _patch_get(BaiduNewsChannel, BAIDU_HTML)

    def tearDown(self):
        try:

            del BaiduNewsChannel._http_get

        except AttributeError:

            pass

    def test_parse_results(self):
        out = self.ch.search("品牌")
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0]["title"], "品牌危机报道")
        self.assertIn("欺诈", out[0]["content"])

    def test_session_fingerprint_consistent(self):
        cookies1 = self.ch.session.cookies()
        cookies2 = self.ch.session.cookies()
        self.assertEqual(cookies1, cookies2)
        self.assertIn("BAIDUID", cookies1)
        self.assertGreaterEqual(len(cookies1["BAIDUID"]), 32)

    def test_safety_verify_triggers_breaker(self):
        _patch_get(BaiduNewsChannel, "百度安全验证 wappass")
        try:
            out = self.ch.search("词")
            self.assertEqual(out, [])
            self.assertTrue(self.ch.breaker.status()["consecutive_failures"] > 0)
        finally:
            try:

                del BaiduNewsChannel._http_get

            except AttributeError:

                pass


class TestEastmoneyLiveChannel(unittest.TestCase):
    """东财 API 通道"""

    def setUp(self):
        self.ch = EastmoneyLiveChannel({})
        payload = {"result": {"cmsArticleWebOld": [
            {"title": "某公司<em>股价</em>大跌",
             "content": "投资者<em>维权</em>进行中",
             "url": "https://finance.eastmoney.com/a/1.html",
             "mediaName": "东财网", "date": "2026-09-10 10:00:00"},
        ]}}
        text = ("jQuery123("
                + jsonlib.dumps(payload, ensure_ascii=False) + ")")
        _patch_get(EastmoneyLiveChannel, text)

    def tearDown(self):
        try:

            del EastmoneyLiveChannel._http_get

        except AttributeError:

            pass

    def test_jsonp_parse(self):
        out = self.ch.search("某公司")
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["title"], "某公司股价大跌")
        self.assertEqual(out[0]["author"], "东财网")
        self.assertIn("维权", out[0]["content"])

    def test_bad_jsonp_returns_empty(self):
        _patch_get(EastmoneyLiveChannel, "not jsonp at all")
        try:
            self.assertEqual(self.ch.search("词"), [])
        finally:
            try:

                del EastmoneyLiveChannel._http_get

            except AttributeError:

                pass


class TestSinaFinanceChannel(unittest.TestCase):
    """新浪财经通道"""

    def setUp(self):
        self.ch = SinaFinanceChannel({})
        _patch_get(SinaFinanceChannel, SINA_HTML)

    def tearDown(self):
        try:

            del SinaFinanceChannel._http_get

        except AttributeError:

            pass

    def test_parse_results(self):
        out = self.ch.search("新浪")
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["title"], "新浪曝光标题")

    def test_publish_time_when_parsed(self):
        out = self.ch.search("新浪")
        self.assertIn(out[0]["publish_time"],
                      ("2026-09-10 10:00:00", out[0]["publish_time"]))


class TestCircuitBreaker(unittest.TestCase):
    """熔断器"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "cb.json")

    def test_opens_at_threshold(self):
        cb = CircuitBreaker("p", state_path=self.path,
                            fail_threshold=3, cooldown_seconds=60)
        cb.record_failure()
        cb.record_failure()
        self.assertFalse(cb.is_open())
        cb.record_failure()
        self.assertTrue(cb.is_open())

    def test_persists_across_instances(self):
        cb = CircuitBreaker("p", state_path=self.path,
                            fail_threshold=1, cooldown_seconds=60)
        cb.record_failure()
        cb2 = CircuitBreaker("p", state_path=self.path)
        self.assertTrue(cb2.is_open())

    def test_success_resets(self):
        cb = CircuitBreaker("p", state_path=self.path,
                            fail_threshold=2, cooldown_seconds=60)
        cb.record_failure()
        cb.record_success()
        cb.record_failure()
        self.assertFalse(cb.is_open())

    def test_cooldown_expiry(self):
        cb = CircuitBreaker("p", state_path=self.path,
                            fail_threshold=1, cooldown_seconds=0)
        cb.record_failure()
        time.sleep(0.02)
        self.assertFalse(cb.is_open())

    def test_status_shape(self):
        cb = CircuitBreaker("p", state_path=self.path,
                            fail_threshold=1, cooldown_seconds=60)
        s = cb.status()
        self.assertIn("open", s)
        self.assertIn("consecutive_failures", s)


class TestPacedSession(unittest.TestCase):
    """会话指纹与配速"""

    def test_pacing_enforces_interval(self):
        s = PacedSession(min_interval=0.05)
        t1 = s.acquire()
        t2 = s.acquire()
        self.assertGreaterEqual(t2 - t1, 0.04)

    def test_seed_cookies_stable(self):
        s = PacedSession(seed_cookies={"K": "V"})
        self.assertEqual(s.cookies(), {"K": "V"})


class TestChannelRegistry(unittest.TestCase):
    """通道注册表"""

    def test_four_live_channels_registered(self):
        self.assertEqual(set(LIVE_CHANNELS.keys()),
                         {"wechat", "baidu_news", "eastmoney", "sina_finance"})

    def test_all_channels_have_capability(self):
        for name, cls in LIVE_CHANNELS.items():
            self.assertEqual(cls.capability["mode"], "live", name)

    def test_ua_pool(self):
        self.assertGreaterEqual(len(_USER_AGENTS), 3)


if __name__ == "__main__":
    unittest.main()

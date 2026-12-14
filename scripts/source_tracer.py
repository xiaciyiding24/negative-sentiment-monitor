"""
源头媒体识别与舆情溯源模块
识别内容原始来源，追踪传播路径，进行跨源交叉验证
"""
import re
import json
import hashlib
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from pathlib import Path

# skill 包根目录（scripts/ 的上一级），用于把默认相对路径锚定到包内
SKILL_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = SKILL_ROOT / "data"


# ── 来源媒体平台映射表 ─────────────────────────────────────────────
SOURCE_MEDIA_MAP = {
    # 中央权威媒体
    "新华社": "xinhua",
    "新华网": "xinhua",
    "人民日报": "peoples_daily",
    "人民网": "peoples_daily",
    "央视新闻": "cctv",
    "央视网": "cctv",
    "中央广播电视总台": "cctv",
    "中国新闻社": "chinanews",
    "中新网": "chinanews",
    "经济日报": "economic_daily",
    "光明日报": "guangming_daily",
    "中国日报": "china_daily",
    "科技日报": "sci_tech_daily",
    "中国青年报": "china_youth_daily",
    "参考消息": "cankaoxiaoxi",
    "环球时报": "global_times",
    "求是杂志": "qiuhe_journal",
    # 财经权威媒体
    "中国证券报": "china_securities",
    "上海证券报": "shanghai_securities",
    "证券时报": "securities_times",
    "证券日报": "securities_daily",
    "第一财经": "yicai",
    "21世纪经济报道": "21cbh",
    "财新": "caixin",
    "财新网": "caixin",
    "经济观察报": "eeo",
    # 主流门户 / 新闻聚合
    "澎湃新闻": "thepaper",
    "界面新闻": "jiemian",
    "新浪": "sina",
    "新浪新闻": "sina",
    "网易": "netease",
    "腾讯": "tencent",
    "腾讯新闻": "tencent",
    "搜狐": "sohu",
    "凤凰网": "ifeng",
    "今日头条": "toutiao",
    # 省级媒体举例
    "南方都市报": "nandu",
    "南方周末": "infzm",
    "新京报": "bjnews",
    "北京青年报": "bqb",
    "华商报": "hsb",
    "齐鲁晚报": "qlwb",
    "扬子晚报": "yzwb",
    "钱江晚报": "qjwb",
    "潇湘晨报": "xxcb",
    "楚天都市报": "ctdsb",
    "现代快报": "xdkb",
    # 自媒体 / 财经社区
    "雪球": "xueqiu",
    "东方财富": "eastmoney",
    "天天基金": "tiantianfund",
    "同花顺": "10jqka",
    "百度百家号": "baijiahao",
    "微信公众号": "wechat_mp",
    "微博": "weibo",
    "知乎": "zhihu",
    "小红书": "xiaohongshu",
    "抖音": "douyin",
}

# ── 来源可信度等级映射 ─────────────────────────────────────────────
# 等级越高，可信度得分越高
CREDIBILITY_TIERS = {
    "权威媒体": 0.9,
    "财经权威": 0.85,
    "省级媒体": 0.7,
    "商业媒体": 0.6,
    "自媒体": 0.4,
    "匿名": 0.2,
}

# 按平台名映射到可信度等级
_PLATFORM_TIER_MAP = {
    "xinhua": "权威媒体", "peoples_daily": "权威媒体", "cctv": "权威媒体",
    "chinanews": "权威媒体", "economic_daily": "权威媒体", "guangming_daily": "权威媒体",
    "china_daily": "权威媒体", "sci_tech_daily": "权威媒体", "china_youth_daily": "权威媒体",
    "cankaoxiaoxi": "权威媒体", "global_times": "权威媒体", "qiuhe_journal": "权威媒体",
    "china_securities": "财经权威", "shanghai_securities": "财经权威",
    "securities_times": "财经权威", "securities_daily": "财经权威",
    "yicai": "财经权威", "21cbh": "财经权威", "caixin": "财经权威", "eeo": "财经权威",
    "thepaper": "商业媒体", "jiemian": "商业媒体", "sina": "商业媒体",
    "netease": "商业媒体", "tencent": "商业媒体", "sohu": "商业媒体",
    "ifeng": "商业媒体", "toutiao": "商业媒体",
    "nandu": "省级媒体", "infzm": "省级媒体", "bjnews": "省级媒体",
    "bqb": "省级媒体", "hsb": "省级媒体", "qlwb": "省级媒体",
    "yzwb": "省级媒体", "qjwb": "省级媒体", "xxcb": "省级媒体",
    "ctdsb": "省级媒体", "xdkb": "省级媒体",
    "xueqiu": "自媒体", "eastmoney": "自媒体", "tiantianfund": "自媒体",
    "10jqka": "自媒体", "baijiahao": "自媒体", "wechat_mp": "自媒体",
    "weibo": "自媒体", "zhihu": "自媒体", "xiaohongshu": "自媒体", "douyin": "自媒体",
}

# ── 来源提取正则模式 ──────────────────────────────────────────────
_SOURCE_PATTERNS = [
    # "据XX报道" / "据XX消息" / "据XX了解"
    (r'据\s*([^\s，。,.]{2,20})\s*(?:报道|消息|了解|获悉|调查|披露)', "据报"),
    # "来源：XX" / "来源:XX" / "来源为XX"
    (r'来源[：:为]\s*([^\s，。,.]{2,20})', "来源标注"),
    # "转自XX" / "转载自XX" / "转发自XX"
    (r'(?:转[载发]自|转自)\s*([^\s，。,.]{2,20})', "转自"),
    # "XX网 记者" / "XX报 记者" / "XX台 记者"
    (r'([^\s，。,.]{2,15}[网报台])\s*记者', "记者署名"),
    # "XX网报道" / "XX报消息"
    (r'([^\s，。,.]{2,15}[网报台])\s*(?:报道|消息|讯)', "媒体标注"),
    # "XX通讯社" / "XX新闻社"
    (r'([^\s，。,.]{2,15}(?:通讯社|新闻社))', "通讯社"),
    # "@XX" 格式的来源提及（常见于微博转载）
    (r'@\s*([^\s@，。,.]{2,20})', "@提及"),
    # "文/XX" / "文 | XX" 作者署名
    (r'文\s*[／/|｜]\s*([^\s，。,.]{2,15})', "作者署名"),
]


class SourceIdentifier:
    """源头媒体识别器 - 识别内容的原始出处"""

    def __init__(self, db_path: str = None, db=None):
        """初始化源头识别器

        Args:
            db_path: 数据库路径（未传 db 时独立开关连接）
            db: 可选共享 Database 实例，传入后复用其带锁连接
        """
        if db is not None:
            self.db_path = db.db_path
            self._shared_db = db
        else:
            self.db_path = db_path or str(DATA_DIR / "monitor.db")
            self._shared_db = None

    def _new_conn(self):
        """获取连接：共享模式下代理到 Database 带锁连接"""
        if self._shared_db is not None:
            return self._shared_db.shared_connection()
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    # ── 公开方法 ────────────────────────────────────────────────

    def identify_source(self, content: str, title: str = "") -> Dict:
        """从内容文本中识别来源媒体

        Args:
            content: 正文内容
            title: 标题（可选，用于辅助判断）

        Returns:
            {
                "source_name": str,         # 识别到的来源名称
                "source_platform_id": str,  # 平台标识符
                "extraction_method": str,   # 提取方式
                "credibility": float,       # 可信度得分
                "credibility_tier": str,    # 可信度等级
                "all_sources": List[Dict]   # 所有发现的来源引用
            }
        """
        if not content and not title:
            return self._empty_source_result()

        full_text = f"{title} {content}"
        found_sources = []

        for pattern, method in _SOURCE_PATTERNS:
            matches = re.finditer(pattern, full_text)
            for match in matches:
                source_name = match.group(1).strip()
                # 过滤过短或纯数字的匹配
                if len(source_name) < 2 or source_name.isdigit():
                    continue
                platform_id = SOURCE_MEDIA_MAP.get(source_name, "")
                credibility = self.get_source_credibility(source_name)
                found_sources.append({
                    "source_name": source_name,
                    "source_platform_id": platform_id,
                    "extraction_method": method,
                    "credibility": credibility,
                    "credibility_tier": self._get_credibility_tier(source_name),
                    "position": match.start(),
                })

        # 去重：同一来源名称只保留第一个
        seen_names = set()
        unique_sources = []
        for src in found_sources:
            if src["source_name"] not in seen_names:
                seen_names.add(src["source_name"])
                unique_sources.append(src)

        if not unique_sources:
            return self._empty_source_result()

        # 取可信度最高的来源作为主来源
        best = max(unique_sources, key=lambda s: s["credibility"])
        return {
            "source_name": best["source_name"],
            "source_platform_id": best["source_platform_id"],
            "extraction_method": best["extraction_method"],
            "credibility": best["credibility"],
            "credibility_tier": best["credibility_tier"],
            "all_sources": unique_sources,
        }

    def get_source_credibility(self, source_name: str) -> float:
        """获取来源可信度得分

        Args:
            source_name: 来源名称

        Returns:
            可信度得分（0.0~1.0）
        """
        platform_id = SOURCE_MEDIA_MAP.get(source_name, "")
        if platform_id:
            tier = _PLATFORM_TIER_MAP.get(platform_id, "匿名")
            return CREDIBILITY_TIERS.get(tier, CREDIBILITY_TIERS["匿名"])

        # 未在映射表中：尝试模糊匹配省级媒体关键字
        province_keywords = [
            "日报", "晚报", "晨报", "都市报", "商报", "时报",
            "早报", "快报", "导报", "周报",
        ]
        if any(kw in source_name for kw in province_keywords):
            return CREDIBILITY_TIERS["省级媒体"]

        # "网" 结尾的大概率是网络媒体
        if source_name.endswith("网"):
            return CREDIBILITY_TIERS.get("商业媒体", 0.6)

        return CREDIBILITY_TIERS["匿名"]

    def save_source_info(self, item_id: int, source_result: Dict) -> None:
        """将识别出的来源信息持久化到数据库

        Args:
            item_id: 关联的 negative_items 行 id
            source_result: identify_source 返回的字典
        """
        conn = self._new_conn()
        try:
            conn.execute(
                """INSERT OR REPLACE INTO content_sources
                   (item_id, source_name, source_platform_id, extraction_method,
                    credibility, credibility_tier, all_sources_json, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    item_id,
                    source_result.get("source_name", ""),
                    source_result.get("source_platform_id", ""),
                    source_result.get("extraction_method", ""),
                    source_result.get("credibility", 0.0),
                    source_result.get("credibility_tier", "匿名"),
                    json.dumps(source_result.get("all_sources", []), ensure_ascii=False),
                    datetime.now().isoformat(),
                ),
            )
            conn.commit()
        except Exception:
            # 表不存在时静默创建
            self._ensure_sources_table(conn)
            try:
                conn.execute(
                    """INSERT OR REPLACE INTO content_sources
                       (item_id, source_name, source_platform_id, extraction_method,
                        credibility, credibility_tier, all_sources_json, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        item_id,
                        source_result.get("source_name", ""),
                        source_result.get("source_platform_id", ""),
                        source_result.get("extraction_method", ""),
                        source_result.get("credibility", 0.0),
                        source_result.get("credibility_tier", "匿名"),
                        json.dumps(source_result.get("all_sources", []), ensure_ascii=False),
                        datetime.now().isoformat(),
                    ),
                )
                conn.commit()
            except Exception:
                pass  # 入库失败不阻断流水线
        finally:
            conn.close()

    # ── 内部方法 ────────────────────────────────────────────────

    def _get_credibility_tier(self, source_name: str) -> str:
        """获取来源可信度等级名称"""
        platform_id = SOURCE_MEDIA_MAP.get(source_name, "")
        if platform_id:
            return _PLATFORM_TIER_MAP.get(platform_id, "匿名")

        province_keywords = [
            "日报", "晚报", "晨报", "都市报", "商报", "时报",
            "早报", "快报", "导报", "周报",
        ]
        if any(kw in source_name for kw in province_keywords):
            return "省级媒体"
        if source_name.endswith("网"):
            return "商业媒体"
        return "匿名"

    def _empty_source_result(self) -> Dict:
        """返回空的来源识别结果"""
        return {
            "source_name": "",
            "source_platform_id": "",
            "extraction_method": "none",
            "credibility": CREDIBILITY_TIERS["匿名"],
            "credibility_tier": "匿名",
            "all_sources": [],
        }

    def _ensure_sources_table(self, conn) -> None:
        """确保 content_sources 表存在"""
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS content_sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_id INTEGER NOT NULL,
                    source_name TEXT,
                    source_platform_id TEXT,
                    extraction_method TEXT,
                    credibility REAL DEFAULT 0.2,
                    credibility_tier TEXT DEFAULT '匿名',
                    all_sources_json TEXT,
                    created_at TEXT NOT NULL
                )
            """)
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_content_sources_item ON content_sources(item_id)"
            )
            conn.commit()
        except Exception:
            pass


class OriginTracer:
    """舆情溯源器 - 追踪内容首发与传播链"""

    def __init__(self, db_path: str = None, db=None):
        """初始化溯源器

        Args:
            db_path: 数据库路径（未传 db 时独立开关连接）
            db: 可选共享 Database 实例，传入后复用其带锁连接
        """
        if db is not None:
            self.db_path = db.db_path
            self._shared_db = db
        else:
            self.db_path = db_path or str(DATA_DIR / "monitor.db")
            self._shared_db = None
        self._ensure_tables()

    def _new_conn(self):
        """获取连接：共享模式下代理到 Database 带锁连接"""
        if self._shared_db is not None:
            return self._shared_db.shared_connection()
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_tables(self) -> None:
        """初始化溯源相关数据表"""
        conn = self._new_conn()
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS content_registry (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content_hash TEXT NOT NULL,
                    url TEXT NOT NULL,
                    title TEXT,
                    platform TEXT,
                    author TEXT,
                    publish_time TEXT,
                    first_seen_time TEXT NOT NULL,
                    content_snapshot TEXT,
                    created_at TEXT NOT NULL
                )
            """)
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_registry_hash ON content_registry(content_hash)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_registry_platform ON content_registry(platform)"
            )
            conn.commit()
        except Exception:
            pass
        finally:
            conn.close()

    # ── 公开方法 ────────────────────────────────────────────────

    def register_content(self, url: str, title: str, content: str,
                         platform: str, author: str = None,
                         publish_time: str = None) -> None:
        """注册一条内容到溯源数据库（用于后续传播链分析）

        Args:
            url: 内容链接
            title: 标题
            content: 正文
            platform: 平台名称
            author: 作者（可选）
            publish_time: 发布时间（可选）
        """
        content_hash = self._content_fingerprint(content)
        conn = self._new_conn()
        try:
            now = datetime.now().isoformat()
            conn.execute(
                """INSERT INTO content_registry
                   (content_hash, url, title, platform, author, publish_time,
                    first_seen_time, content_snapshot, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    content_hash, url, title, platform, author,
                    publish_time, now, content[:2000], now,
                ),
            )
            conn.commit()
        except Exception:
            pass  # 注册失败不阻断流水线
        finally:
            conn.close()

    def trace_origin(self, url: str, title: str, content: str,
                     platform: str) -> Dict:
        """追踪内容的起源与传播链

        对比已注册的同内容记录，判断首发 vs 转载，构建传播链。

        Args:
            url: 当前内容链接
            title: 标题
            content: 正文
            platform: 当前平台

        Returns:
            {
                "is_original": bool,
                "origin_url": str,
                "origin_platform": str,
                "origin_time": str,
                "spread_chain": List[Dict],
                "spread_count": int,
            }
        """
        content_hash = self._content_fingerprint(content)
        chain = self.get_spread_chain(content_hash)

        if not chain:
            # 数据库中没有历史记录，无法判断，视为"可能是首发"
            return {
                "is_original": True,
                "origin_url": url,
                "origin_platform": platform,
                "origin_time": datetime.now().isoformat(),
                "spread_chain": [],
                "spread_count": 0,
            }

        # 按发布时间排序，最早的是首发
        def _sort_key(item):
            pt = item.get("publish_time") or ""
            return pt if pt else item.get("first_seen_time", "")

        sorted_chain = sorted(chain, key=_sort_key)
        earliest = sorted_chain[0]

        # 判断当前 URL 是否就是首发
        is_original = (earliest.get("url") == url)

        # 如果当前 URL 不在链中，追加
        current_in_chain = any(entry.get("url") == url for entry in sorted_chain)
        if not current_in_chain:
            sorted_chain.append({
                "url": url,
                "platform": platform,
                "publish_time": datetime.now().isoformat(),
                "first_seen_time": datetime.now().isoformat(),
            })

        return {
            "is_original": is_original,
            "origin_url": earliest.get("url", ""),
            "origin_platform": earliest.get("platform", ""),
            "origin_time": earliest.get("publish_time") or earliest.get("first_seen_time", ""),
            "spread_chain": sorted_chain,
            "spread_count": len(sorted_chain),
        }

    def get_spread_chain(self, content_hash: str) -> List[Dict]:
        """根据内容指纹获取传播链

        Args:
            content_hash: MD5 内容指纹

        Returns:
            同一内容在各平台的注册记录列表
        """
        conn = self._new_conn()
        try:
            cursor = conn.execute(
                """SELECT url, title, platform, author, publish_time, first_seen_time
                   FROM content_registry WHERE content_hash = ?
                   ORDER BY publish_time ASC, first_seen_time ASC""",
                (content_hash,),
            )
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except Exception:
            return []
        finally:
            conn.close()

    # ── 内部方法 ────────────────────────────────────────────────

    @staticmethod
    def _content_fingerprint(content: str) -> str:
        """对正文做标准化后计算 MD5 指纹（用于去重和传播链匹配）"""
        if not content:
            return hashlib.md5(b"").hexdigest()
        # 保留中文、字母、数字，移除标点和空白
        cleaned = re.sub(r'[^\w\u4e00-\u9fff]+', '', content)
        return hashlib.md5(cleaned.encode("utf-8")).hexdigest()


class ContentVerifier:
    """跨源交叉验证器 - 对比多个平台对同一话题的报道"""

    # 否定词（用于识别矛盾表述）
    _NEGATION_INDICATORS = [
        "否认", "辟谣", "不实", "虚假", "谣言", "误导",
        "不存在", "没有", "并非", "并非如此",
    ]

    # 肯定词
    _AFFIRMATION_INDICATORS = [
        "确认", "证实", "属实", "确实", "已经", "公布",
        "披露", "通报", "表明",
    ]

    def cross_verify(self, results: List[Dict]) -> Dict:
        """对多个平台的搜索结果进行交叉验证

        Args:
            results: 多平台结果列表，每项包含
                {"platform", "title", "content", "url", "author"}

        Returns:
            {
                "agreement_score": float,
                "source_count": int,
                "confirming_sources": List[str],
                "contradicting_sources": List[str],
                "verification_status": str,
            }
        """
        if not results:
            return {
                "agreement_score": 0.0,
                "source_count": 0,
                "confirming_sources": [],
                "contradicting_sources": [],
                "verification_status": "无数据",
            }

        source_count = len(results)
        confirming = []
        contradicting = []

        # 提取每条结果的核心关键词
        keyword_sets = []
        for result in results:
            text = f"{result.get('title', '')} {result.get('content', '')}"
            kw = self._extract_core_keywords(text)
            keyword_sets.append(kw)

        # 以第一条结果为基准，与其他逐一比较
        if source_count >= 2:
            base_kw = keyword_sets[0]
            base_text = f"{results[0].get('title', '')} {results[0].get('content', '')}"
            base_sentiment = self._detect_sentiment_direction(base_text)

            for i in range(1, source_count):
                platform = results[i].get("platform", f"来源{i+1}")
                compare_text = f"{results[i].get('title', '')} {results[i].get('content', '')}"
                compare_sentiment = self._detect_sentiment_direction(compare_text)

                # 关键词重叠度
                overlap = self._keyword_overlap(base_kw, keyword_sets[i])
                # 情感方向一致性
                sentiment_aligned = (base_sentiment == compare_sentiment or
                                     base_sentiment == "neutral" or
                                     compare_sentiment == "neutral")

                if overlap >= 0.3 and sentiment_aligned:
                    confirming.append(platform)
                elif not sentiment_aligned and overlap >= 0.2:
                    contradicting.append(platform)
                elif overlap < 0.15:
                    # 关键词几乎无重叠，视为无关或矛盾
                    contradicting.append(platform)
                else:
                    confirming.append(platform)
        else:
            # 只有一个来源，视为自行确认
            confirming.append(results[0].get("platform", "来源1"))

        total = max(source_count, 1)
        agreement_score = len(confirming) / total

        # 验证状态判定
        if agreement_score >= 0.8 and source_count >= 3:
            status = "多源高度一致"
        elif agreement_score >= 0.6:
            status = "多数来源一致"
        elif agreement_score >= 0.4:
            status = "存在分歧"
        else:
            status = "多源矛盾"

        return {
            "agreement_score": round(agreement_score, 3),
            "source_count": source_count,
            "confirming_sources": confirming,
            "contradicting_sources": contradicting,
            "verification_status": status,
        }

    def calculate_truth_probability(self, results: List[Dict]) -> float:
        """根据交叉验证结果计算事实概率

        综合来源数量、一致度、来源可信度得出一个 0~1 的概率值。

        Args:
            results: 多平台结果列表

        Returns:
            事实概率（0.0~1.0）
        """
        if not results:
            return 0.0

        verification = self.cross_verify(results)

        # 基础分 = 一致度
        base_score = verification["agreement_score"]

        # 来源数量加分：每多一个独立来源 +0.05，上限 +0.2
        source_bonus = min(0.2, max(0, verification["source_count"] - 1) * 0.05)

        # 来源可信度加权
        identifier = SourceIdentifier()
        credibility_scores = []
        for result in results:
            source_result = identifier.identify_source(
                result.get("content", ""), result.get("title", "")
            )
            credibility_scores.append(source_result["credibility"])

        avg_credibility = (sum(credibility_scores) / len(credibility_scores)
                           if credibility_scores else 0.2)

        # 矛盾惩罚
        contradiction_penalty = len(verification["contradicting_sources"]) * 0.1

        # 最终得分
        probability = base_score * 0.5 + source_bonus + avg_credibility * 0.3 - contradiction_penalty
        return round(max(0.0, min(1.0, probability)), 3)

    # ── 内部方法 ────────────────────────────────────────────────

    @staticmethod
    def _extract_core_keywords(text: str) -> set:
        """从文本中提取核心关键词（长度>=2的中文词组和英文词）"""
        # 中文词组（连续中文字符，长度>=2）
        cn_words = set(re.findall(r'[\u4e00-\u9fff]{2,}', text))
        # 英文单词（长度>=3）
        en_words = set(w.lower() for w in re.findall(r'[a-zA-Z]{3,}', text))
        # 去除停用词
        stop_words = {"的", "了", "在", "是", "有", "和", "与", "被", "对", "等",
                       "这", "那", "也", "都", "就", "不", "把", "将", "从", "为",
                       "但", "而", "却", "还", "又", "或", "及", "其", "中", "上",
                       "下", "大", "小", "多", "少", "可以", "已经", "一个", "一些"}
        return (cn_words | en_words) - stop_words

    @staticmethod
    def _keyword_overlap(kw_set1: set, kw_set2: set) -> float:
        """计算两个关键词集合的 Jaccard 重叠度"""
        if not kw_set1 or not kw_set2:
            return 0.0
        intersection = len(kw_set1 & kw_set2)
        union = len(kw_set1 | kw_set2)
        return intersection / union if union > 0 else 0.0

    def _detect_sentiment_direction(self, text: str) -> str:
        """检测文本情感方向（正面 / 负面 / 中性）"""
        neg_count = sum(1 for w in self._NEGATION_INDICATORS if w in text)
        pos_count = sum(1 for w in self._AFFIRMATION_INDICATORS if w in text)
        if neg_count > pos_count + 1:
            return "negative"
        elif pos_count > neg_count + 1:
            return "positive"
        return "neutral"

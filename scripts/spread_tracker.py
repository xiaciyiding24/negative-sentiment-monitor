"""
转载与舆情演绎监控模块
追踪舆情传播路径，检测内容改编和歪曲
"""
import re
import json
import hashlib
from typing import Dict, List, Optional, Tuple, Set
from pathlib import Path
from datetime import datetime
from difflib import SequenceMatcher
import sqlite3


class SpreadTracker:
    """转载追踪器 - 监控舆情传播路径"""
    
    # 平台域名映射
    PLATFORM_DOMAINS = {
        "weibo.com": "微博",
        "mp.weixin.qq.com": "微信公众号",
        "zhihu.com": "知乎",
        "toutiao.com": "今日头条",
        "baijiahao.baidu.com": "百家号",
        "bilibili.com": "B站",
        "xiaohongshu.com": "小红书",
        "douyin.com": "抖音",
        "kuaishou.com": "快手",
        "sohu.com": "搜狐",
        "163.com": "网易",
        "sina.com.cn": "新浪",
        "qq.com": "腾讯",
        "eastmoney.com": "东方财富",
        "guba.eastmoney.com": "东方财富股吧",
        "fund.eastmoney.com": "天天基金",
        "xueqiu.com": "雪球",
        "10jqka.com.cn": "同花顺",
        "tieba.baidu.com": "百度贴吧",
        "douban.com": "豆瓣",
        "thepaper.cn": "澎湃新闻",
        "caixin.com": "财新网",
        "caixinglobal.com": "财新国际",
        "jiemian.com": "界面新闻",
        "yicai.com": "第一财经",
        "21jingji.com": "21世纪经济报道",
        "nbd.com.cn": "每日经济新闻",
        "eeo.com.cn": "经济观察报",
        "stcn.com": "证券时报网",
        "hexun.com": "和讯网",
        "sohu.com": "搜狐",
        "163.com": "网易",
        "southcn.com": "南方日报",
        "ifeng.com": "凤凰",
        "gelonghui.com": "格隆汇",
        "howbuy.com": "好买基金",
        "gelei.com": "格雷资产"
    }
    
    def __init__(self, db_path: str = "data/monitor.db", db=None):
        """初始化转载追踪器

        Args:
            db_path: 数据库路径（未传 db 时独立开关连接）
            db: 可选共享 Database 实例，传入后复用其带锁连接
        """
        self.db_path = db.db_path if db is not None else db_path
        self._shared_db = db
        self._init_spread_tables()

    def _new_conn(self):
        """获取连接：共享模式下代理到 Database 带锁连接"""
        if self._shared_db is not None:
            return self._shared_db.shared_connection()
        return sqlite3.connect(self.db_path)
    
    def _init_spread_tables(self):
        """初始化转载追踪表"""
        conn = self._new_conn()
        cursor = conn.cursor()
        
        # 原始舆情表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS spread_originals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_id TEXT UNIQUE NOT NULL,
                url TEXT NOT NULL,
                title TEXT,
                content_hash TEXT,
                platform TEXT,
                author TEXT,
                publish_time TEXT,
                first_seen_time TEXT NOT NULL,
                content_snapshot TEXT,
                created_at TEXT NOT NULL
            )
        """)
        
        # 转载记录表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS spread_reposts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_id TEXT NOT NULL,
                repost_url TEXT NOT NULL,
                repost_title TEXT,
                repost_platform TEXT,
                repost_author TEXT,
                repost_time TEXT,
                content_similarity REAL,
                repost_type TEXT,
                content_hash TEXT,
                first_seen_time TEXT NOT NULL,
                status TEXT DEFAULT 'active',
                created_at TEXT NOT NULL,
                FOREIGN KEY (original_id) REFERENCES spread_originals(original_id)
            )
        """)
        
        # 舆情演绎记录表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS spread_derivations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_id TEXT NOT NULL,
                derivation_url TEXT NOT NULL,
                derivation_title TEXT,
                derivation_platform TEXT,
                derivation_author TEXT,
                derivation_time TEXT,
                derivation_type TEXT,
                similarity_score REAL,
                key_changes TEXT,
                sentiment_shift TEXT,
                risk_level TEXT,
                content_hash TEXT,
                first_seen_time TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (original_id) REFERENCES spread_originals(original_id)
            )
        """)
        
        # 创建索引
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_spread_originals_hash ON spread_originals(content_hash)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_spread_reposts_original ON spread_reposts(original_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_spread_reposts_platform ON spread_reposts(repost_platform)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_spread_derivations_original ON spread_derivations(original_id)")
        
        conn.commit()
        conn.close()
    
    def register_original(self, url: str, title: str, content: str,
                         platform: str, author: str = None,
                         publish_time: str = None) -> str:
        """注册原始舆情"""
        content_hash = self._compute_content_hash(content)
        original_id = self._generate_id("ORIG", url, content_hash)
        
        conn = self._new_conn()
        cursor = conn.cursor()
        
        try:
            now = datetime.now().isoformat()
            cursor.execute("""
                INSERT OR IGNORE INTO spread_originals (
                    original_id, url, title, content_hash, platform,
                    author, publish_time, first_seen_time, content_snapshot, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (original_id, url, title, content_hash, platform,
                  author, publish_time, now, content[:1000], now))
            conn.commit()
        finally:
            conn.close()
        
        return original_id
    
    def _compute_content_hash(self, content: str) -> str:
        """计算内容哈希（保留中文字符）"""
        # 保留中文字符、英文字母和数字，移除空白和标点
        cleaned = re.sub(r'[\s\W_]+', '', content, flags=re.UNICODE)
        # 进一步移除常见标点但保留中文
        cleaned = re.sub(r'[^\w\u4e00-\u9fff]+', '', cleaned)
        return hashlib.md5(cleaned.encode('utf-8')).hexdigest()
    
    def _generate_id(self, prefix: str, url: str, content_hash: str) -> str:
        """生成唯一ID"""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
        hash_str = hashlib.md5(f"{url}{content_hash}{timestamp}".encode()).hexdigest()[:8]
        return f"{prefix}-{timestamp}-{hash_str}"
    
    def _compute_similarity(self, text1: str, text2: str) -> float:
        """计算文本相似度"""
        if not text1 or not text2:
            return 0.0
        matcher = SequenceMatcher(None, text1, text2)
        return matcher.ratio()
    
    def detect_repost(self, url: str, title: str, content: str,
                     platform: str, author: str = None,
                     publish_time: str = None) -> Optional[Dict]:
        """检测是否为转载"""
        content_hash = self._compute_content_hash(content)
        originals = self._find_similar_originals(content, content_hash)
        
        if not originals:
            return None
        
        best_match = originals[0]
        similarity = best_match["similarity"]
        
        if similarity >= 0.7:
            repost_type = self._classify_repost_type(
                best_match["platform"], platform, similarity
            )
            repost_id = self._record_repost(
                best_match["original_id"], url, title, platform, author,
                publish_time, similarity, repost_type, content_hash
            )
            return {
                "is_repost": True,
                "repost_id": repost_id,
                "original_id": best_match["original_id"],
                "original_url": best_match["url"],
                "original_platform": best_match["platform"],
                "similarity": similarity,
                "repost_type": repost_type
            }
        
        return None
    
    def detect_derivation(self, url: str, title: str, content: str,
                         platform: str, author: str = None,
                         publish_time: str = None) -> Optional[Dict]:
        """检测是否为舆情演绎"""
        originals = self._find_related_originals(content)
        
        if not originals:
            return None
        
        for original in originals:
            similarity = original["similarity"]
            
            if 0.3 <= similarity <= 0.8:
                changes = self._analyze_content_changes(
                    original.get("content_snapshot", ""), content
                )
                derivation_type = self._classify_derivation_type(changes)
                sentiment_shift = self._analyze_sentiment_shift(
                    original.get("content_snapshot", ""), content
                )
                risk_level = self._assess_derivation_risk(
                    derivation_type, sentiment_shift, platform
                )
                
                derivation_id = self._record_derivation(
                    original["original_id"], url, title, platform, author,
                    publish_time, derivation_type, similarity, changes,
                    sentiment_shift, risk_level
                )
                
                return {
                    "is_derivation": True,
                    "derivation_id": derivation_id,
                    "original_id": original["original_id"],
                    "original_url": original["url"],
                    "derivation_type": derivation_type,
                    "similarity": similarity,
                    "key_changes": changes["key_changes"],
                    "sentiment_shift": sentiment_shift,
                    "risk_level": risk_level
                }
        
        return None
    
    def _find_similar_originals(self, content: str, content_hash: str) -> List[Dict]:
        """查找相似的原始舆情（优化性能：先精确匹配，再限制相似度计算范围）"""
        conn = self._new_conn()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            # 1. 先尝试精确匹配（哈希相同）
            cursor.execute("SELECT * FROM spread_originals WHERE content_hash = ?", (content_hash,))
            exact_matches = [dict(row) for row in cursor.fetchall()]
            
            if exact_matches:
                return [{**match, "similarity": 1.0} for match in exact_matches]
            
            # 2. 限制相似度计算的范围（只计算最近100条记录）
            cursor.execute("""
                SELECT * FROM spread_originals 
                ORDER BY first_seen_time DESC 
                LIMIT 100
            """)
            recent_originals = [dict(row) for row in cursor.fetchall()]
            
            similar = []
            for original in recent_originals:
                # 快速预筛选：如果标题完全不同，跳过
                original_title = original.get("title", "")
                if original_title and len(set(original_title) & set(content[:50])) < 3:
                    continue
                
                similarity = self._compute_similarity(
                    original.get("content_snapshot", ""), content
                )
                if similarity >= 0.7:
                    similar.append({**original, "similarity": similarity})
            
            similar.sort(key=lambda x: x["similarity"], reverse=True)
            return similar
        finally:
            conn.close()
    
    def _find_related_originals(self, content: str) -> List[Dict]:
        """查找相关的原始舆情（用于检测演绎，优化性能）"""
        conn = self._new_conn()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            # 限制查询范围，只检查最近50条记录
            cursor.execute("""
                SELECT * FROM spread_originals 
                ORDER BY first_seen_time DESC 
                LIMIT 50
            """)
            recent_originals = [dict(row) for row in cursor.fetchall()]
            
            related = []
            for original in recent_originals:
                similarity = self._compute_similarity(
                    original.get("content_snapshot", ""), content
                )
                if 0.3 <= similarity <= 0.9:
                    related.append({**original, "similarity": similarity})
            
            related.sort(key=lambda x: x["similarity"], reverse=True)
            return related
        finally:
            conn.close()
    
    def _classify_repost_type(self, original_platform: str, repost_platform: str,
                             similarity: float) -> str:
        """分类转载类型"""
        if similarity >= 0.95:
            return "原文转载"
        elif similarity >= 0.8:
            if original_platform == repost_platform:
                return "同平台转载"
            else:
                return "跨平台转载"
        else:
            return "改编转载"
    
    def _analyze_content_changes(self, original: str, current: str) -> Dict:
        """分析内容变化"""
        if not original or not current:
            return {"similarity": 0.0, "key_changes": []}
        
        similarity = self._compute_similarity(original, current)
        key_changes = []
        
        sensational_words = ["震惊", "突发", "揭秘", "曝光", "内幕", "真相"]
        for word in sensational_words:
            if word in current and word not in original:
                key_changes.append(f"添加标题党词汇: {word}")
        
        negative_words = ["欺诈", "骗局", "造假", "违规", "违法", "腐败"]
        for word in negative_words:
            if word in current and word not in original:
                key_changes.append(f"添加负面词汇: {word}")
        
        return {"similarity": similarity, "key_changes": key_changes}
    
    def _classify_derivation_type(self, changes: Dict) -> str:
        """分类演绎类型"""
        key_changes = changes.get("key_changes", [])
        
        if any("标题党" in str(c) for c in key_changes):
            return "夸大演绎"
        elif any("负面" in str(c) for c in key_changes):
            return "歪曲演绎"
        elif changes.get("similarity", 0) < 0.5:
            return "断章取义"
        return "改编演绎"
    
    def _analyze_sentiment_shift(self, original: str, current: str) -> str:
        """分析情感倾向变化"""
        negative_words = ["欺诈", "骗局", "造假", "违规", "违法", "腐败", "丑闻"]
        positive_words = ["优秀", "卓越", "成功", "创新", "突破"]
        
        original_neg = sum(1 for w in negative_words if w in original)
        current_neg = sum(1 for w in negative_words if w in current)
        
        shift = current_neg - original_neg
        
        if shift < -2:
            return "明显负面化"
        elif shift < 0:
            return "轻微负面化"
        elif shift > 2:
            return "明显正面化"
        elif shift > 0:
            return "轻微正面化"
        return "情感稳定"
    
    def _assess_derivation_risk(self, derivation_type: str, sentiment_shift: str, platform: str) -> str:
        """评估演绎风险等级"""
        risk_score = 0
        type_risks = {"夸大演绎": 3, "歪曲演绎": 4, "断章取义": 4, "改编演绎": 2}
        risk_score += type_risks.get(derivation_type, 1)
        
        sentiment_risks = {"明显负面化": 4, "轻微负面化": 2}
        risk_score += sentiment_risks.get(sentiment_shift, 0)
        
        high_risk_platforms = ["微博", "抖音", "快手", "今日头条"]
        if platform in high_risk_platforms:
            risk_score += 2
        
        if risk_score >= 6:
            return "high"
        elif risk_score >= 3:
            return "medium"
        return "low"
    
    def _record_repost(self, original_id: str, url: str, title: str,
                      platform: str, author: str, publish_time: str,
                      similarity: float, repost_type: str, content_hash: str) -> str:
        """记录转载"""
        repost_id = self._generate_id("REPOST", url, content_hash)
        conn = self._new_conn()
        cursor = conn.cursor()
        
        try:
            now = datetime.now().isoformat()
            cursor.execute("""
                INSERT INTO spread_reposts (
                    original_id, repost_url, repost_title, repost_platform,
                    repost_author, repost_time, content_similarity, repost_type,
                    content_hash, first_seen_time, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (original_id, url, title, platform, author, publish_time,
                  similarity, repost_type, content_hash, now, now))
            conn.commit()
        finally:
            conn.close()
        
        return repost_id
    
    def _record_derivation(self, original_id: str, url: str, title: str,
                          platform: str, author: str, publish_time: str,
                          derivation_type: str, similarity: float,
                          changes: Dict, sentiment_shift: str, risk_level: str) -> str:
        """记录演绎"""
        content_hash = self._compute_content_hash(title + url)
        derivation_id = self._generate_id("DERIV", url, content_hash)
        conn = self._new_conn()
        cursor = conn.cursor()
        
        try:
            now = datetime.now().isoformat()
            cursor.execute("""
                INSERT INTO spread_derivations (
                    original_id, derivation_url, derivation_title,
                    derivation_platform, derivation_author, derivation_time,
                    derivation_type, similarity_score, key_changes,
                    sentiment_shift, risk_level, content_hash, first_seen_time, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (original_id, url, title, platform, author, publish_time,
                  derivation_type, similarity, json.dumps(changes, ensure_ascii=False),
                  sentiment_shift, risk_level, content_hash, now, now))
            conn.commit()
        finally:
            conn.close()
        
        return derivation_id
    
    def get_spread_report(self, original_id: str) -> Dict:
        """获取传播报告"""
        conn = self._new_conn()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            cursor.execute("SELECT * FROM spread_originals WHERE original_id = ?", (original_id,))
            original = dict(cursor.fetchone() or {})
            
            cursor.execute("SELECT * FROM spread_reposts WHERE original_id = ? ORDER BY first_seen_time", (original_id,))
            reposts = [dict(row) for row in cursor.fetchall()]
            
            cursor.execute("SELECT * FROM spread_derivations WHERE original_id = ? ORDER BY first_seen_time", (original_id,))
            derivations = [dict(row) for row in cursor.fetchall()]
            
            platform_dist = {}
            for repost in reposts:
                platform = repost.get("repost_platform", "未知")
                platform_dist[platform] = platform_dist.get(platform, 0) + 1
            
            risk_level = "low"
            if len(reposts) > 10 or any(d.get("risk_level") == "high" for d in derivations):
                risk_level = "high"
            elif len(reposts) > 5 or any(d.get("risk_level") == "medium" for d in derivations):
                risk_level = "medium"
            
            return {
                "original": original,
                "reposts": reposts,
                "derivations": derivations,
                "statistics": {
                    "total_reposts": len(reposts),
                    "total_derivations": len(derivations),
                    "total_spread": len(reposts) + len(derivations),
                    "platform_distribution": platform_dist,
                    "risk_level": risk_level
                }
            }
        finally:
            conn.close()
    
    def search_reposts(self, keyword: str = None, platform: str = None, limit: int = 100) -> List[Dict]:
        """搜索转载记录"""
        conn = self._new_conn()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            query = "SELECT * FROM spread_reposts WHERE 1=1"
            params = []
            
            if keyword:
                query += " AND (repost_title LIKE ? OR repost_url LIKE ?)"
                params.extend([f"%{keyword}%", f"%{keyword}%"])
            
            if platform:
                query += " AND repost_platform = ?"
                params.append(platform)
            
            query += " ORDER BY first_seen_time DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()
    
    def search_derivations(self, keyword: str = None, platform: str = None,
                          risk_level: str = None, limit: int = 100) -> List[Dict]:
        """搜索演绎记录"""
        conn = self._new_conn()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            query = "SELECT * FROM spread_derivations WHERE 1=1"
            params = []
            
            if keyword:
                query += " AND (derivation_title LIKE ? OR derivation_url LIKE ?)"
                params.extend([f"%{keyword}%", f"%{keyword}%"])
            
            if platform:
                query += " AND derivation_platform = ?"
                params.append(platform)
            
            if risk_level:
                query += " AND risk_level = ?"
                params.append(risk_level)
            
            query += " ORDER BY first_seen_time DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()
    
    def get_statistics(self) -> Dict:
        """获取统计数据"""
        conn = self._new_conn()
        cursor = conn.cursor()
        
        try:
            stats = {}
            cursor.execute("SELECT COUNT(*) FROM spread_originals")
            stats["total_originals"] = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM spread_reposts")
            stats["total_reposts"] = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM spread_derivations")
            stats["total_derivations"] = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM spread_derivations WHERE risk_level = 'high'")
            stats["high_risk_derivations"] = cursor.fetchone()[0]
            return stats
        finally:
            conn.close()

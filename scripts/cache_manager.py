"""
缓存管理模块 - 搜索结果 TTL 缓存 + URL 指纹去重
避免重复扫描时对同一平台同一关键词反复出网，并为增量监控提供 URL 级去重依据
"""
import json
import hashlib
import re
from threading import Lock
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

# 默认缓存有效期（秒）：24 小时
DEFAULT_TTL_SECONDS = 24 * 3600
# 默认最大缓存条目数，超出后按最旧写入时间淘汰
DEFAULT_MAX_ENTRIES = 2000

# 参与指纹计算的 URL 查询参数（跟踪类参数剔除后再算指纹）
_STRIP_QUERY_PARAMS = re.compile(r"^(utm_\w+|spm|from|share_token|vd|nsukey)$", re.IGNORECASE)


def url_fingerprint(url: str) -> str:
    """计算 URL 指纹：归一化后取 md5

    归一化规则：
    - scheme 与 host 转小写
    - 剔除尾斜杠
    - 剔除跟踪类查询参数（utm_* / spm / from 等）
    - 剔除 fragment
    """
    if not url:
        return hashlib.md5(b"").hexdigest()
    u = url.strip()
    # 去 fragment
    u = u.split("#", 1)[0]
    # scheme 与 host 小写（只处理有 scheme 的，相对地址保持原样小写处理）
    m = re.match(r"^(https?://)([^/?#]+)(.*)$", u, flags=re.IGNORECASE)
    if m:
        scheme, host, rest = m.groups()
        u = scheme.lower() + host.lower() + rest
    # 剔除跟踪参数
    if "?" in u:
        base, query = u.split("?", 1)
        kept = []
        for pair in query.split("&"):
            key = pair.split("=", 1)[0]
            if key and _STRIP_QUERY_PARAMS.match(key):
                continue
            kept.append(pair)
        u = base + ("?" + "&".join(kept) if kept else "")
    # 折叠查询串前的路径尾斜杠（/a/?id=1 与 /a?id=1 视为同页）
    u = re.sub(r"/\?", "?", u)
    # 去尾斜杠
    u = u.rstrip("/")
    return hashlib.md5(u.encode("utf-8")).hexdigest()


class CacheManager:
    """搜索结果缓存（JSON 文件持久化 + TTL 淘汰 + 容量上限）

    Attributes:
        cache_path: 缓存文件路径（data/search_cache.json）
        default_ttl: 默认缓存有效期（秒）
    """

    def __init__(self, cache_path: str = "data/search_cache.json",
                 default_ttl: int = DEFAULT_TTL_SECONDS,
                 max_entries: int = DEFAULT_MAX_ENTRIES):
        """初始化缓存管理器

        Args:
            cache_path: 缓存文件路径
            default_ttl: 默认缓存有效期（秒）
            max_entries: 最大缓存条目数
        """
        self.cache_path = Path(cache_path)
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.default_ttl = default_ttl
        self.max_entries = max_entries
        self._lock = Lock()
        self._cache: Dict[str, Dict[str, Any]] = self._load()

    def _load(self) -> Dict[str, Dict[str, Any]]:
        """从磁盘加载缓存，损坏时视为空"""
        if not self.cache_path.exists():
            return {}
        try:
            with open(self.cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except (json.JSONDecodeError, OSError):
            return {}

    def _persist(self):
        """写回磁盘"""
        with open(self.cache_path, "w", encoding="utf-8") as f:
            json.dump(self._cache, f, ensure_ascii=False)

    @staticmethod
    def make_key(platform: str, keyword: str) -> str:
        """构造缓存键：平台 + 关键词归一化（小写、去空白）"""
        kw = re.sub(r"\s+", "", (keyword or "").lower())
        return f"{(platform or '').lower()}::{kw}"

    def get(self, platform: str, keyword: str) -> Optional[List[Dict]]:
        """读取缓存；过期或不存在返回 None"""
        key = self.make_key(platform, keyword)
        with self._lock:
            entry = self._cache.get(key)
            if not entry:
                return None
            if self._is_expired(entry):
                del self._cache[key]
                return None
            return entry.get("results")

    def set(self, platform: str, keyword: str, results: List[Dict],
            ttl: int = None) -> None:
        """写入缓存，超容量时淘汰最旧条目"""
        key = self.make_key(platform, keyword)
        now = datetime.now().isoformat()
        with self._lock:
            self._cache[key] = {
                "results": results,
                "cached_at": now,
                "ttl": ttl if ttl is not None else self.default_ttl,
            }
            self._evict_if_needed()
            self._persist()

    def _is_expired(self, entry: Dict[str, Any],
                    now: datetime = None) -> bool:
        """判断条目是否过期"""
        try:
            cached_at = datetime.fromisoformat(entry["cached_at"])
        except (KeyError, ValueError, TypeError):
            return True
        now = now or datetime.now()
        age = (now - cached_at).total_seconds()
        return age > entry.get("ttl", self.default_ttl)

    def _evict_if_needed(self):
        """清理过期项；仍超容量则按 cached_at 淘汰最旧"""
        now = datetime.now()
        expired = [k for k, v in self._cache.items() if self._is_expired(v, now)]
        for k in expired:
            del self._cache[k]
        if len(self._cache) <= self.max_entries:
            return
        overflow = len(self._cache) - self.max_entries
        oldest = sorted(self._cache.items(),
                        key=lambda kv: kv[1].get("cached_at", ""))
        for k, _ in oldest[:overflow]:
            del self._cache[k]

    def cleanup(self) -> int:
        """清理全部过期条目，返回清理数量"""
        with self._lock:
            now = datetime.now()
            expired = [k for k, v in self._cache.items()
                       if self._is_expired(v, now)]
            for k in expired:
                del self._cache[k]
            if expired:
                self._persist()
            return len(expired)

    def clear(self) -> None:
        """清空缓存"""
        with self._lock:
            self._cache = {}
            self._persist()

    def stats(self) -> Dict[str, Any]:
        """缓存统计：条目数 / 文件大小 / 路径"""
        with self._lock:
            size = self.cache_path.stat().st_size if self.cache_path.exists() else 0
            return {
                "entries": len(self._cache),
                "file_size": size,
                "path": str(self.cache_path),
                "max_entries": self.max_entries,
                "default_ttl": self.default_ttl,
            }

    # ---- 结果级去重（增量监控用） ----

    def dedup_results(self, results: List[Dict],
                      seen_store: Dict[str, str] = None) -> tuple:
        """按 URL 指纹对搜索结果去重

        Args:
            results: 搜索结果列表（须含 url 字段）
            seen_store: 可选的已见指纹仓（如 {"fp": iso_time}），
                        传入时跨扫描周期去重并回写新指纹

        Returns:
            (去重后的结果列表, 新增指纹列表)
        """
        seen = seen_store if seen_store is not None else {}
        out, new_fps = [], []
        for item in results:
            fp = url_fingerprint(item.get("url", ""))
            if not fp or fp in seen:
                continue
            seen[fp] = datetime.now().isoformat()
            item = dict(item)
            item["url_fingerprint"] = fp
            out.append(item)
            new_fps.append(fp)
        return out, new_fps

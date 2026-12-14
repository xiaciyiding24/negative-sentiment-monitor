"""
数据库模块 - SQLite 持久化存储
"""
import sqlite3
import json
import threading
from datetime import datetime
from typing import List, Dict, Optional, Any
from pathlib import Path


class Database:
    """SQLite 数据库管理器

    统一连接入口：scan/archive/spread/complaint 等模块可共享同一实例，
    内部以可重入锁串行化读写，避免多线程写冲突。
    """

    def __init__(self, db_path: str = "data/monitor.db"):
        """初始化数据库连接"""
        self.db_path = db_path
        self._lock = threading.RLock()
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()

    def cursor(self) -> sqlite3.Cursor:
        """获取游标（调用方在锁内使用）"""
        return self.conn.cursor()

    def shared_connection(self):
        """返回共享连接代理：close() 为 no-op，供模块级方法复用

        使 archive/spread 等逐操作开关连接的旧代码无需改动即可
        运行在共享连接上（含 :memory: 库）。代理 close() 时回滚
        残留事务并释放内部锁，与旧代码 finally conn.close() 模式匹配。
        """
        db = self
        proxy = self.conn
        db._lock.acquire()

        class _SharedConn:
            def cursor(self):
                return proxy.cursor()

            def commit(self):
                proxy.commit()

            def execute(self, sql, params=()):
                return proxy.execute(sql, params)

            def close(self):
                try:
                    if proxy.in_transaction:
                        proxy.rollback()
                finally:
                    db._lock.release()

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                self.close()
                return False

        return _SharedConn()
    
    def _create_tables(self):
        """创建数据表"""
        cursor = self.conn.cursor()
        
        # 监控对象配置表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS monitors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                keywords TEXT NOT NULL,
                aliases TEXT,
                enabled INTEGER DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(name, type)
            )
        """)
        
        # 扫描结果表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS scan_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                monitor_id INTEGER NOT NULL,
                platform TEXT NOT NULL,
                scan_time TEXT NOT NULL,
                total_count INTEGER DEFAULT 0,
                negative_count INTEGER DEFAULT 0,
                status TEXT DEFAULT 'success',
                error_msg TEXT,
                FOREIGN KEY (monitor_id) REFERENCES monitors(id)
            )
        """)
        
        # 负面舆情条目表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS negative_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scan_result_id INTEGER NOT NULL,
                monitor_id INTEGER NOT NULL,
                platform TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT,
                url TEXT,
                author TEXT,
                publish_time TEXT,
                sentiment_score REAL,
                severity TEXT DEFAULT 'normal',
                keywords_matched TEXT,
                status TEXT DEFAULT 'pending',
                created_at TEXT NOT NULL,
                FOREIGN KEY (scan_result_id) REFERENCES scan_results(id),
                FOREIGN KEY (monitor_id) REFERENCES monitors(id)
            )
        """)
        
        # 投诉记录表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                negative_item_id INTEGER NOT NULL,
                channel TEXT NOT NULL,
                complaint_text TEXT NOT NULL,
                complaint_type TEXT DEFAULT 'auto',
                submit_time TEXT,
                complaint_number TEXT,
                status TEXT DEFAULT 'draft',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (negative_item_id) REFERENCES negative_items(id)
            )
        """)
        
        # 投诉进度表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS complaint_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                note TEXT,
                updated_by TEXT DEFAULT 'system',
                created_at TEXT NOT NULL,
                FOREIGN KEY (complaint_id) REFERENCES complaints(id)
            )
        """)
        
        # 日历事件表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS calendar_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                start_time TEXT NOT NULL,
                end_time TEXT,
                reminder_time TEXT,
                related_id INTEGER,
                synced INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        
        self.conn.commit()
    
    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        """执行 SQL 语句"""
        with self._lock:
            cursor = self.conn.cursor()
            cursor.execute(sql, params)
            self.conn.commit()
            return cursor
    
    def fetchone(self, sql: str, params: tuple = ()) -> Optional[Dict]:
        """查询单条记录"""
        cursor = self.execute(sql, params)
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def fetchall(self, sql: str, params: tuple = ()) -> List[Dict]:
        """查询多条记录"""
        cursor = self.execute(sql, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def insert_monitor(self, name: str, type: str, keywords: List[str], 
                      aliases: List[str] = None) -> int:
        """插入监控对象"""
        now = datetime.now().isoformat()
        cursor = self.execute(
            """INSERT INTO monitors (name, type, keywords, aliases, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (name, type, json.dumps(keywords, ensure_ascii=False),
             json.dumps(aliases or [], ensure_ascii=False), now, now)
        )
        return cursor.lastrowid
    
    def get_monitors(self, enabled_only: bool = True) -> List[Dict]:
        """获取监控对象列表"""
        sql = "SELECT * FROM monitors"
        if enabled_only:
            sql += " WHERE enabled = 1"
        return self.fetchall(sql)
    
    def insert_scan_result(self, monitor_id: int, platform: str,
                          total_count: int = 0, negative_count: int = 0,
                          status: str = 'success', error_msg: str = None) -> int:
        """插入扫描结果"""
        cursor = self.execute(
            """INSERT INTO scan_results 
               (monitor_id, platform, scan_time, total_count, negative_count, status, error_msg)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (monitor_id, platform, datetime.now().isoformat(),
             total_count, negative_count, status, error_msg)
        )
        return cursor.lastrowid
    
    def insert_negative_item(self, scan_result_id: int, monitor_id: int,
                            platform: str, title: str, content: str = None,
                            url: str = None, author: str = None,
                            publish_time: str = None, sentiment_score: float = None,
                            severity: str = 'normal', keywords_matched: List[str] = None) -> int:
        """插入负面舆情条目"""
        cursor = self.execute(
            """INSERT INTO negative_items
               (scan_result_id, monitor_id, platform, title, content, url, author,
                publish_time, sentiment_score, severity, keywords_matched, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (scan_result_id, monitor_id, platform, title, content, url, author,
             publish_time, sentiment_score, severity,
             json.dumps(keywords_matched or [], ensure_ascii=False),
             datetime.now().isoformat())
        )
        return cursor.lastrowid
    
    def get_pending_negative_items(self, monitor_id: int = None) -> List[Dict]:
        """获取待处理的负面舆情"""
        sql = "SELECT * FROM negative_items WHERE status = 'pending'"
        params = []
        if monitor_id:
            sql += " AND monitor_id = ?"
            params.append(monitor_id)
        sql += " ORDER BY created_at DESC"
        return self.fetchall(sql, tuple(params))
    
    def insert_complaint(self, negative_item_id: int, channel: str,
                        complaint_text: str, complaint_type: str = 'auto') -> int:
        """插入投诉记录"""
        now = datetime.now().isoformat()
        cursor = self.execute(
            """INSERT INTO complaints
               (negative_item_id, channel, complaint_text, complaint_type, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (negative_item_id, channel, complaint_text, complaint_type, now, now)
        )
        return cursor.lastrowid
    
    def update_complaint_status(self, complaint_id: int, status: str,
                               complaint_number: str = None):
        """更新投诉状态"""
        now = datetime.now().isoformat()
        if complaint_number:
            self.execute(
                """UPDATE complaints SET status = ?, complaint_number = ?, 
                   submit_time = ?, updated_at = ? WHERE id = ?""",
                (status, complaint_number, now, now, complaint_id)
            )
        else:
            self.execute(
                "UPDATE complaints SET status = ?, updated_at = ? WHERE id = ?",
                (status, now, complaint_id)
            )
    
    def insert_complaint_progress(self, complaint_id: int, status: str,
                                 note: str = None, updated_by: str = 'system'):
        """插入投诉进度"""
        self.execute(
            """INSERT INTO complaint_progress (complaint_id, status, note, updated_by, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (complaint_id, status, note, updated_by, datetime.now().isoformat())
        )
    
    def get_complaint_progress(self, complaint_id: int) -> List[Dict]:
        """获取投诉进度历史"""
        return self.fetchall(
            "SELECT * FROM complaint_progress WHERE complaint_id = ? ORDER BY created_at DESC",
            (complaint_id,)
        )
    
    def insert_calendar_event(self, event_type: str, title: str,
                             start_time: str, description: str = None,
                             end_time: str = None, reminder_time: str = None,
                             related_id: int = None) -> int:
        """插入日历事件"""
        cursor = self.execute(
            """INSERT INTO calendar_events
               (event_type, title, description, start_time, end_time, reminder_time, related_id, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (event_type, title, description, start_time, end_time, reminder_time,
             related_id, datetime.now().isoformat())
        )
        return cursor.lastrowid
    
    def get_unsynced_calendar_events(self) -> List[Dict]:
        """获取未同步的日历事件"""
        return self.fetchall(
            "SELECT * FROM calendar_events WHERE synced = 0 ORDER BY start_time"
        )
    
    def mark_calendar_synced(self, event_id: int):
        """标记日历事件已同步"""
        self.execute(
            "UPDATE calendar_events SET synced = 1 WHERE id = ?",
            (event_id,)
        )
    
    def close(self):
        """关闭数据库连接"""
        self.conn.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

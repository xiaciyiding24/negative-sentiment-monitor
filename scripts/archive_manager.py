"""
存档管理模块 - 记录舆情处理全流程
支持原始文章链接、截图、处理过程、最终效果、复盘经验的完整记录
"""
import json
import os
import hashlib
from typing import Dict, List, Optional, Tuple
from pathlib import Path
from datetime import datetime
import sqlite3


class ArchiveManager:
    """存档管理器 - 记录舆情处理全流程"""
    
    def __init__(self, db_path: str = "data/monitor.db",
                 archive_dir: str = "data/archives", db=None):
        """初始化存档管理器

        Args:
            db_path: 数据库路径（未传 db 时独立开关连接）
            archive_dir: 存档目录（保存截图等文件）
            db: 可选共享 Database 实例，传入后复用其带锁连接
        """
        self.db_path = db.db_path if db is not None else db_path
        self._shared_db = db
        self.archive_dir = Path(archive_dir)
        self.archive_dir.mkdir(parents=True, exist_ok=True)

        # 创建截图子目录
        self.screenshots_dir = self.archive_dir / "screenshots"
        self.screenshots_dir.mkdir(exist_ok=True)

        # 初始化数据库表
        self._init_archive_tables()

    def _new_conn(self):
        """获取连接：共享模式下代理到 Database 带锁连接"""
        if self._shared_db is not None:
            return self._shared_db.shared_connection()
        return sqlite3.connect(self.db_path)
    
    def _init_archive_tables(self):
        """初始化存档相关的数据库表"""
        conn = self._new_conn()
        cursor = conn.cursor()
        
        # 主存档表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS archives (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                archive_id TEXT UNIQUE NOT NULL,
                
                -- 原始信息
                original_url TEXT NOT NULL,
                original_title TEXT,
                original_content TEXT,
                original_platform TEXT,
                original_author TEXT,
                original_publish_time TEXT,
                screenshot_path TEXT,
                
                -- 舆情分析
                sentiment_category TEXT,
                sentiment_severity TEXT,
                sentiment_score REAL,
                matched_keywords TEXT,
                
                -- 投诉处理
                complaint_target TEXT,
                complaint_text TEXT,
                complaint_category TEXT,
                complaint_channel TEXT,
                complaint_number TEXT,
                complaint_time TEXT,
                
                -- 处理进度
                status TEXT DEFAULT 'pending',
                submit_time TEXT,
                first_response_time TEXT,
                resolved_time TEXT,
                
                -- 最终效果
                result TEXT,
                takedown_success BOOLEAN,
                takedown_time TEXT,
                impact_assessment TEXT,
                
                -- 复盘总结
                lessons_learned TEXT,
                problems_encountered TEXT,
                improvement_suggestions TEXT,
                
                -- 元数据
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                reporter_name TEXT,
                reporter_contact TEXT,
                
                -- 扩展字段
                metadata TEXT
            )
        """)
        
        # 处理过程记录表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS archive_timeline (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                archive_id TEXT NOT NULL,
                action_type TEXT NOT NULL,
                action_time TEXT NOT NULL,
                action_detail TEXT,
                operator TEXT,
                notes TEXT,
                FOREIGN KEY (archive_id) REFERENCES archives(archive_id)
            )
        """)
        
        # 证据材料表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS archive_evidence (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                archive_id TEXT NOT NULL,
                evidence_type TEXT NOT NULL,
                evidence_path TEXT,
                evidence_url TEXT,
                evidence_content TEXT,
                evidence_hash TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (archive_id) REFERENCES archives(archive_id)
            )
        """)
        
        # 创建索引
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_archives_status ON archives(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_archives_platform ON archives(original_platform)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_archives_created ON archives(created_at)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_timeline_archive ON archive_timeline(archive_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_evidence_archive ON archive_evidence(archive_id)")
        
        conn.commit()
        conn.close()
    
    def create_archive(self, negative_item: Dict, complaint_info: Dict = None,
                      reporter_info: Dict = None) -> str:
        """创建新的存档记录
        
        Args:
            negative_item: 负面舆情信息
            complaint_info: 投诉信息
            reporter_info: 举报人信息
            
        Returns:
            存档ID
        """
        # 生成唯一存档ID
        archive_id = self._generate_archive_id(negative_item)
        
        now = datetime.now().isoformat()
        
        conn = self._new_conn()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO archives (
                    archive_id, original_url, original_title, original_content,
                    original_platform, original_author, original_publish_time,
                    sentiment_category, sentiment_severity, sentiment_score,
                    complaint_target, complaint_text, complaint_category,
                    complaint_channel, status, created_at, updated_at,
                    reporter_name, reporter_contact
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                archive_id,
                negative_item.get("url", ""),
                negative_item.get("title", ""),
                negative_item.get("content", ""),
                negative_item.get("platform", ""),
                negative_item.get("author", ""),
                negative_item.get("publish_time", ""),
                negative_item.get("sentiment_category", ""),
                negative_item.get("sentiment_severity", ""),
                negative_item.get("sentiment_score", 0),
                (complaint_info or {}).get("target", ""),
                (complaint_info or {}).get("text", ""),
                (complaint_info or {}).get("category", ""),
                (complaint_info or {}).get("channel", ""),
                "pending",
                now,
                now,
                (reporter_info or {}).get("name", ""),
                (reporter_info or {}).get("phone", "")
            ))
            
            # 记录创建事件
            self._add_timeline(cursor, archive_id, "created", "创建存档记录")
            
            conn.commit()
            
        finally:
            conn.close()
        
        return archive_id
    
    def _generate_archive_id(self, negative_item: Dict) -> str:
        """生成唯一存档ID"""
        import random
        url = negative_item.get("url", "")
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")  # 包含微秒
        random_suffix = random.randint(1000, 9999)
        hash_str = hashlib.md5(f"{url}{timestamp}{random_suffix}".encode()).hexdigest()[:8]
        return f"ARCH-{timestamp}-{hash_str}"
    
    def save_screenshot(self, archive_id: str, screenshot_data: bytes,
                       filename: str = None) -> str:
        """保存截图
        
        Args:
            archive_id: 存档ID
            screenshot_data: 截图数据（bytes）
            filename: 文件名（可选）
            
        Returns:
            截图文件路径
        """
        if filename is None:
            filename = f"{archive_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.png"
        
        screenshot_path = self.screenshots_dir / filename
        
        with open(screenshot_path, 'wb') as f:
            f.write(screenshot_data)
        
        # 更新数据库
        conn = self._new_conn()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                UPDATE archives SET screenshot_path = ?, updated_at = ?
                WHERE archive_id = ?
            """, (str(screenshot_path), datetime.now().isoformat(), archive_id))
            
            # 记录截图保存事件
            self._add_timeline(cursor, archive_id, "screenshot_saved", 
                             f"保存截图: {filename}")
            
            # 添加到证据表
            self._add_evidence(cursor, archive_id, "screenshot", 
                             evidence_path=str(screenshot_path))
            
            conn.commit()
            
        finally:
            conn.close()
        
        return str(screenshot_path)
    
    def save_screenshot_from_url(self, archive_id: str, url: str) -> Optional[str]:
        """从URL保存截图（需要浏览器自动化）
        
        Args:
            archive_id: 存档ID
            url: 页面URL
            
        Returns:
            截图文件路径，失败返回None
        """
        try:
            from playwright.sync_api import sync_playwright
            
            filename = f"{archive_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.png"
            screenshot_path = self.screenshots_dir / filename
            
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                page.goto(url, wait_until="networkidle", timeout=30000)
                page.screenshot(path=str(screenshot_path), full_page=True)
                browser.close()
            
            # 更新数据库
            conn = self._new_conn()
            cursor = conn.cursor()
            
            try:
                cursor.execute("""
                    UPDATE archives SET screenshot_path = ?, updated_at = ?
                    WHERE archive_id = ?
                """, (str(screenshot_path), datetime.now().isoformat(), archive_id))
                
                self._add_timeline(cursor, archive_id, "screenshot_captured", 
                                 f"自动截图: {url}")
                self._add_evidence(cursor, archive_id, "screenshot", 
                                 evidence_path=str(screenshot_path),
                                 evidence_url=url)
                
                conn.commit()
                
            finally:
                conn.close()
            
            return str(screenshot_path)
            
        except Exception as e:
            print(f"截图失败: {e}")
            return None
    
    def update_complaint_info(self, archive_id: str, complaint_info: Dict):
        """更新投诉信息
        
        Args:
            archive_id: 存档ID
            complaint_info: 投诉信息
        """
        conn = self._new_conn()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                UPDATE archives SET 
                    complaint_target = COALESCE(?, complaint_target),
                    complaint_text = COALESCE(?, complaint_text),
                    complaint_category = COALESCE(?, complaint_category),
                    complaint_channel = COALESCE(?, complaint_channel),
                    complaint_number = COALESCE(?, complaint_number),
                    complaint_time = COALESCE(?, complaint_time),
                    updated_at = ?
                WHERE archive_id = ?
            """, (
                complaint_info.get("target"),
                complaint_info.get("text"),
                complaint_info.get("category"),
                complaint_info.get("channel"),
                complaint_info.get("number"),
                complaint_info.get("time"),
                datetime.now().isoformat(),
                archive_id
            ))
            
            self._add_timeline(cursor, archive_id, "complaint_updated", 
                             f"更新投诉信息: {complaint_info.get('channel', '')}")
            
            conn.commit()
            
        finally:
            conn.close()
    
    def update_status(self, archive_id: str, status: str, notes: str = None):
        """更新处理状态
        
        Args:
            archive_id: 存档ID
            status: 新状态（pending/processing/submitted/resolved/failed）
            notes: 备注
        """
        conn = self._new_conn()
        cursor = conn.cursor()
        
        try:
            now = datetime.now().isoformat()
            
            update_fields = {"status": status, "updated_at": now}
            
            if status == "submitted":
                update_fields["submit_time"] = now
            elif status == "resolved":
                update_fields["resolved_time"] = now
            
            # 构建更新语句
            set_clause = ", ".join(f"{k} = ?" for k in update_fields.keys())
            values = list(update_fields.values()) + [archive_id]
            
            cursor.execute(f"""
                UPDATE archives SET {set_clause} WHERE archive_id = ?
            """, values)
            
            self._add_timeline(cursor, archive_id, f"status_{status}", 
                             f"状态变更为: {status}", notes=notes)
            
            conn.commit()
            
        finally:
            conn.close()
    
    def record_result(self, archive_id: str, result: Dict):
        """记录最终结果
        
        Args:
            archive_id: 存档ID
            result: 结果信息
        """
        conn = self._new_conn()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                UPDATE archives SET 
                    result = ?,
                    takedown_success = ?,
                    takedown_time = ?,
                    impact_assessment = ?,
                    updated_at = ?
                WHERE archive_id = ?
            """, (
                json.dumps(result, ensure_ascii=False),
                result.get("takedown_success", False),
                result.get("takedown_time"),
                result.get("impact_assessment"),
                datetime.now().isoformat(),
                archive_id
            ))
            
            self._add_timeline(cursor, archive_id, "result_recorded", 
                             f"记录结果: {'成功' if result.get('takedown_success') else '失败'}")
            
            conn.commit()
            
        finally:
            conn.close()
    
    def add_lessons_learned(self, archive_id: str, lessons: Dict):
        """添加复盘经验
        
        Args:
            archive_id: 存档ID
            lessons: 经验教训
        """
        conn = self._new_conn()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                UPDATE archives SET 
                    lessons_learned = ?,
                    problems_encountered = ?,
                    improvement_suggestions = ?,
                    updated_at = ?
                WHERE archive_id = ?
            """, (
                lessons.get("learned", ""),
                lessons.get("problems", ""),
                lessons.get("suggestions", ""),
                datetime.now().isoformat(),
                archive_id
            ))
            
            self._add_timeline(cursor, archive_id, "lessons_added", 
                             "添加复盘经验")
            
            conn.commit()
            
        finally:
            conn.close()
    
    def add_evidence(self, archive_id: str, evidence_type: str,
                    evidence_path: str = None, evidence_url: str = None,
                    evidence_content: str = None):
        """添加证据材料
        
        Args:
            archive_id: 存档ID
            evidence_type: 证据类型（screenshot/document/link/text）
            evidence_path: 证据文件路径
            evidence_url: 证据URL
            evidence_content: 证据内容
        """
        conn = self._new_conn()
        cursor = conn.cursor()
        
        try:
            self._add_evidence(cursor, archive_id, evidence_type,
                             evidence_path=evidence_path,
                             evidence_url=evidence_url,
                             evidence_content=evidence_content)
            
            self._add_timeline(cursor, archive_id, "evidence_added", 
                             f"添加证据: {evidence_type}")
            
            conn.commit()
            
        finally:
            conn.close()
    
    def _add_timeline(self, cursor, archive_id: str, action_type: str,
                     action_detail: str, operator: str = None, notes: str = None):
        """添加时间线记录"""
        cursor.execute("""
            INSERT INTO archive_timeline (
                archive_id, action_type, action_time, action_detail, operator, notes
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            archive_id, action_type, datetime.now().isoformat(),
            action_detail, operator, notes
        ))
    
    def _add_evidence(self, cursor, archive_id: str, evidence_type: str,
                     evidence_path: str = None, evidence_url: str = None,
                     evidence_content: str = None):
        """添加证据记录"""
        # 计算内容哈希
        content_hash = None
        if evidence_content:
            content_hash = hashlib.md5(evidence_content.encode()).hexdigest()
        
        cursor.execute("""
            INSERT INTO archive_evidence (
                archive_id, evidence_type, evidence_path, evidence_url,
                evidence_content, evidence_hash, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            archive_id, evidence_type, evidence_path, evidence_url,
            evidence_content, content_hash, datetime.now().isoformat()
        ))
    
    def get_archive(self, archive_id: str) -> Optional[Dict]:
        """获取存档详情
        
        Args:
            archive_id: 存档ID
            
        Returns:
            存档信息字典
        """
        conn = self._new_conn()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            cursor.execute("SELECT * FROM archives WHERE archive_id = ?", (archive_id,))
            row = cursor.fetchone()
            
            if row:
                archive = dict(row)
                
                # 获取时间线
                cursor.execute("""
                    SELECT * FROM archive_timeline 
                    WHERE archive_id = ? ORDER BY action_time
                """, (archive_id,))
                archive["timeline"] = [dict(r) for r in cursor.fetchall()]
                
                # 获取证据
                cursor.execute("""
                    SELECT * FROM archive_evidence 
                    WHERE archive_id = ? ORDER BY created_at
                """, (archive_id,))
                archive["evidence"] = [dict(r) for r in cursor.fetchall()]
                
                return archive
            
            return None
            
        finally:
            conn.close()
    
    def list_archives(self, status: str = None, platform: str = None,
                     limit: int = 100, offset: int = 0) -> List[Dict]:
        """列出存档记录
        
        Args:
            status: 筛选状态
            platform: 筛选平台
            limit: 返回数量限制
            offset: 偏移量
            
        Returns:
            存档列表
        """
        conn = self._new_conn()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            query = "SELECT * FROM archives WHERE 1=1"
            params = []
            
            if status:
                query += " AND status = ?"
                params.append(status)
            
            if platform:
                query += " AND original_platform = ?"
                params.append(platform)
            
            query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
            
        finally:
            conn.close()
    
    def search_archives(self, keyword: str, limit: int = 50) -> List[Dict]:
        """搜索存档
        
        Args:
            keyword: 搜索关键词
            limit: 返回数量限制
            
        Returns:
            匹配的存档列表
        """
        conn = self._new_conn()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT * FROM archives 
                WHERE original_title LIKE ? OR original_content LIKE ?
                   OR complaint_text LIKE ? OR lessons_learned LIKE ?
                ORDER BY created_at DESC LIMIT ?
            """, (f"%{keyword}%",) * 4 + (limit,))
            
            return [dict(row) for row in cursor.fetchall()]
            
        finally:
            conn.close()
    
    def get_statistics(self) -> Dict:
        """获取存档统计"""
        conn = self._new_conn()
        cursor = conn.cursor()
        
        try:
            stats = {}
            
            # 总数
            cursor.execute("SELECT COUNT(*) FROM archives")
            stats["total"] = cursor.fetchone()[0]
            
            # 按状态统计
            cursor.execute("""
                SELECT status, COUNT(*) as count 
                FROM archives GROUP BY status
            """)
            stats["by_status"] = {row[0]: row[1] for row in cursor.fetchall()}
            
            # 按平台统计
            cursor.execute("""
                SELECT original_platform, COUNT(*) as count 
                FROM archives GROUP BY original_platform
                ORDER BY count DESC
            """)
            stats["by_platform"] = {row[0]: row[1] for row in cursor.fetchall()}
            
            # 成功率
            cursor.execute("""
                SELECT COUNT(*) FROM archives WHERE takedown_success = 1
            """)
            success_count = cursor.fetchone()[0]
            stats["success_rate"] = success_count / stats["total"] if stats["total"] > 0 else 0
            
            # 平均处理时间（天）
            cursor.execute("""
                SELECT AVG(julianday(resolved_time) - julianday(created_at))
                FROM archives WHERE resolved_time IS NOT NULL
            """)
            avg_days = cursor.fetchone()[0]
            stats["avg_processing_days"] = round(avg_days, 1) if avg_days else 0
            
            return stats
            
        finally:
            conn.close()
    
    def generate_report(self, archive_id: str) -> str:
        """生成存档报告
        
        Args:
            archive_id: 存档ID
            
        Returns:
            格式化的报告文本
        """
        archive = self.get_archive(archive_id)
        
        if not archive:
            return f"未找到存档: {archive_id}"
        
        report = f"""# 舆情处理存档报告

## 基本信息
- **存档ID**: {archive['archive_id']}
- **创建时间**: {archive['created_at']}
- **当前状态**: {archive['status']}

## 原始舆情
- **来源平台**: {archive['original_platform']}
- **原文标题**: {archive['original_title']}
- **原文链接**: {archive['original_url']}
- **发布时间**: {archive['original_publish_time']}
- **发布者**: {archive['original_author']}

### 原文内容
{archive['original_content'][:500]}{'...' if len(archive.get('original_content', '')) > 500 else ''}

## 舆情分析
- **分类**: {archive['sentiment_category']}
- **严重程度**: {archive['sentiment_severity']}
- **情感得分**: {archive['sentiment_score']}

## 投诉处理
- **投诉渠道**: {archive['complaint_channel']}
- **投诉分类**: {archive['complaint_category']}
- **投诉单号**: {archive['complaint_number']}

### 投诉文案
{archive['complaint_text'][:500]}{'...' if len(archive.get('complaint_text', '')) > 500 else ''}

## 处理时间线
"""
        
        for event in archive.get("timeline", []):
            report += f"- **{event['action_time']}**: {event['action_detail']}\n"
            if event.get("notes"):
                report += f"  备注: {event['notes']}\n"
        
        report += f"""
## 最终结果
- **是否删除**: {'是' if archive.get('takedown_success') else '否'}
- **删除时间**: {archive.get('takedown_time', 'N/A')}
- **影响评估**: {archive.get('impact_assessment', 'N/A')}

## 复盘总结
### 经验教训
{archive.get('lessons_learned', '暂无')}

### 遇到问题
{archive.get('problems_encountered', '暂无')}

### 改进建议
{archive.get('improvement_suggestions', '暂无')}

## 证据材料
"""
        
        for evidence in archive.get("evidence", []):
            report += f"- **{evidence['evidence_type']}**: "
            if evidence.get("evidence_path"):
                report += evidence['evidence_path']
            elif evidence.get("evidence_url"):
                report += evidence['evidence_url']
            report += "\n"
        
        report += f"""
---
报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        
        return report
    
    def export_archive(self, archive_id: str, output_path: str = None) -> str:
        """导出存档为JSON文件
        
        Args:
            archive_id: 存档ID
            output_path: 输出路径（可选）
            
        Returns:
            导出文件路径
        """
        archive = self.get_archive(archive_id)
        
        if not archive:
            raise ValueError(f"未找到存档: {archive_id}")
        
        if output_path is None:
            output_path = f"data/archives/{archive_id}_export.json"
        
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(archive, f, ensure_ascii=False, indent=2)
        
        return output_path


class ArchiveTemplates:
    """存档复盘模板"""
    
    @staticmethod
    def generate_lessons_template(archive: Dict) -> Dict:
        """生成复盘经验模板
        
        Args:
            archive: 存档信息
            
        Returns:
            复盘经验字典
        """
        success = archive.get("takedown_success", False)
        platform = archive.get("original_platform", "")
        category = archive.get("sentiment_category", "")
        
        if success:
            template = {
                "learned": f"1. 针对{platform}平台的{category}类投诉成功\n"
                          f"2. 投诉文案要素完整，证据充分\n"
                          f"3. 选择了合适的投诉渠道",
                "problems": "1. 处理周期可能较长\n2. 需要多次跟进",
                "suggestions": "1. 继续保持证据收集的良好习惯\n"
                             "2. 建立投诉模板库提高效率\n"
                             "3. 定期跟踪投诉进度"
            }
        else:
            template = {
                "learned": f"1. {platform}平台的{category}类投诉需改进\n"
                          f"2. 可能需要更充分的证据\n"
                          f"3. 考虑选择其他投诉渠道",
                "problems": "1. 投诉未成功删除\n2. 平台审核标准不明确",
                "suggestions": "1. 补充更多证据材料\n"
                             "2. 尝试向监管平台投诉\n"
                             "3. 考虑法律途径\n"
                             "4. 记录失败原因用于后续改进"
            }
        
        return template
    
    @staticmethod
    def generate_impact_assessment(archive: Dict) -> str:
        """生成影响评估
        
        Args:
            archive: 存档信息
            
        Returns:
            影响评估文本
        """
        severity = archive.get("sentiment_severity", "normal")
        platform = archive.get("original_platform", "")
        
        assessments = {
            "urgent": "该舆情传播范围广，影响严重，已对企业声誉造成重大损害。需立即采取行动。",
            "serious": "该舆情具有一定传播力，可能对企业造成负面影响。建议尽快处理。",
            "normal": "该舆情影响范围有限，但仍需关注。可按正常流程处理。"
        }
        
        return assessments.get(severity, "影响程度待评估")

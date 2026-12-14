"""
日历集成系统 - 支持系统日历/iCalendar/本地记录
"""
import json
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from pathlib import Path


class IcsGenerator:
    """iCalendar 文件生成器"""
    
    def __init__(self, output_dir: str = "data/calendar"):
        """初始化生成器"""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_ics(self, events: List[Dict], filename: str = None) -> str:
        """生成 iCalendar 文件
        
        Args:
            events: 事件列表
            filename: 输出文件名
        
        Returns:
            生成的文件路径
        """
        if filename is None:
            filename = f"sentiment_monitor_{datetime.now().strftime('%Y%m%d_%H%M%S')}.ics"
        
        filepath = self.output_dir / filename
        
        # 生成 ICS 内容
        ics_content = self._build_ics_content(events)
        
        # 写入文件
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(ics_content)
        
        return str(filepath)
    
    def _build_ics_content(self, events: List[Dict]) -> str:
        """构建 ICS 内容"""
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//Sentiment Monitor//CN",
            "CALSCALE:GREGORIAN",
            "METHOD:PUBLISH"
        ]
        
        for event in events:
            lines.extend(self._build_event(event))
        
        lines.append("END:VCALENDAR")
        
        return "\r\n".join(lines)
    
    def _build_event(self, event: Dict) -> List[str]:
        """构建单个事件"""
        lines = ["BEGIN:VEVENT"]
        
        # UID
        uid = event.get("id", f"{datetime.now().timestamp()}")
        lines.append(f"UID:{uid}@sentiment-monitor")
        
        # DTSTAMP
        dtstamp = datetime.now().strftime("%Y%m%dT%H%M%S")
        lines.append(f"DTSTAMP:{dtstamp}")
        
        # DTSTART
        start_time = event.get("start_time", datetime.now().isoformat())
        dtstart = self._format_datetime(start_time)
        lines.append(f"DTSTART:{dtstart}")
        
        # DTEND
        end_time = event.get("end_time")
        if end_time:
            dtend = self._format_datetime(end_time)
            lines.append(f"DTEND:{dtend}")
        
        # SUMMARY
        summary = event.get("title", "舆情监控事件")
        lines.append(f"SUMMARY:{summary}")
        
        # DESCRIPTION
        description = event.get("description", "")
        if description:
            # ICS 描述需要转义换行符
            description = description.replace("\n", "\\n")
            lines.append(f"DESCRIPTION:{description}")
        
        # 提醒
        reminder_time = event.get("reminder_time")
        if reminder_time:
            lines.append("BEGIN:VALARM")
            lines.append("ACTION:DISPLAY")
            lines.append(f"TRIGGER:-PT15M")  # 提前 15 分钟
            lines.append(f"DESCRIPTION:{summary}")
            lines.append("END:VALARM")
        
        lines.append("END:VEVENT")
        
        return lines
    
    def _format_datetime(self, iso_time: str) -> str:
        """格式化日期时间为 ICS 格式"""
        try:
            dt = datetime.fromisoformat(iso_time)
            return dt.strftime("%Y%m%dT%H%M%S")
        except:
            return datetime.now().strftime("%Y%m%dT%H%M%S")


class LocalCalendar:
    """本地日历记录"""
    
    def __init__(self, db):
        """初始化本地日历"""
        self.db = db
    
    def add_event(self, event_type: str, title: str, start_time: str,
                 description: str = None, end_time: str = None,
                 reminder_time: str = None, related_id: int = None) -> int:
        """添加事件"""
        return self.db.insert_calendar_event(
            event_type, title, start_time, description, end_time, reminder_time, related_id
        )
    
    def get_events(self, start_date: str = None, end_date: str = None,
                  event_type: str = None) -> List[Dict]:
        """获取事件列表"""
        sql = "SELECT * FROM calendar_events WHERE 1=1"
        params = []
        
        if start_date:
            sql += " AND start_time >= ?"
            params.append(start_date)
        
        if end_date:
            sql += " AND start_time <= ?"
            params.append(end_date)
        
        if event_type:
            sql += " AND event_type = ?"
            params.append(event_type)
        
        sql += " ORDER BY start_time"
        
        return self.db.fetchall(sql, tuple(params))
    
    def get_today_events(self) -> List[Dict]:
        """获取今日事件"""
        today = datetime.now().date().isoformat()
        tomorrow = (datetime.now().date() + timedelta(days=1)).isoformat()
        return self.get_events(start_date=today, end_date=tomorrow)
    
    def get_upcoming_events(self, days: int = 7) -> List[Dict]:
        """获取未来事件"""
        today = datetime.now().date().isoformat()
        future = (datetime.now().date() + timedelta(days=days)).isoformat()
        return self.get_events(start_date=today, end_date=future)
    
    def mark_synced(self, event_id: int):
        """标记已同步"""
        self.db.mark_calendar_synced(event_id)
    
    def get_unsynced_events(self) -> List[Dict]:
        """获取未同步事件"""
        return self.db.get_unsynced_calendar_events()


class WindowsCalendarSync:
    """Windows 系统日历同步"""
    
    def __init__(self):
        """初始化 Windows 日历同步"""
        self.available = self._check_availability()
    
    def _check_availability(self) -> bool:
        """检查 Windows 日历 API 可用性"""
        try:
            import win32com.client
            return True
        except ImportError:
            return False
    
    def sync_event(self, event: Dict) -> bool:
        """同步事件到 Windows 日历
        
        Args:
            event: 事件信息
        
        Returns:
            是否成功
        """
        if not self.available:
            print("[警告] Windows 日历 API 不可用,请安装 pywin32")
            return False
        
        try:
            import win32com.client
            
            # 创建 Outlook 应用对象
            outlook = win32com.client.Dispatch("Outlook.Application")
            namespace = outlook.GetNamespace("MAPI")
            calendar = namespace.GetDefaultFolder(9)  # 9 = olFolderCalendar
            
            # 创建约会项
            appointment = calendar.Items.Add()
            
            # 设置属性
            appointment.Subject = event.get("title", "舆情监控事件")
            appointment.Start = self._parse_datetime(event.get("start_time"))
            
            if event.get("end_time"):
                appointment.End = self._parse_datetime(event.get("end_time"))
            else:
                appointment.Duration = 60  # 默认 60 分钟
            
            if event.get("description"):
                appointment.Body = event.get("description")
            
            # 设置提醒
            if event.get("reminder_time"):
                appointment.ReminderSet = True
                appointment.ReminderMinutesBeforeStart = 15
            
            # 保存
            appointment.Save()
            
            print(f"[成功] 事件已同步到 Windows 日历: {event.get('title')}")
            return True
            
        except Exception as e:
            print(f"[错误] 同步 Windows 日历失败: {e}")
            return False
    
    def _parse_datetime(self, iso_time: str) -> str:
        """解析 ISO 时间为 Outlook 格式"""
        try:
            dt = datetime.fromisoformat(iso_time)
            return dt.strftime("%Y-%m-%d %H:%M")
        except:
            return datetime.now().strftime("%Y-%m-%d %H:%M")


class CalendarSync:
    """日历同步管理器"""
    
    def __init__(self, db, config: Dict = None):
        """初始化日历同步管理器"""
        self.db = db
        self.config = config or {}
        
        # 初始化三种同步方式
        self.local_calendar = LocalCalendar(db)
        self.ics_generator = IcsGenerator()
        self.windows_sync = WindowsCalendarSync()
    
    def add_scan_event(self, scan_result: Dict) -> int:
        """添加扫描事件"""
        title = f"舆情扫描 - {scan_result.get('platform', '全平台')}"
        description = f"扫描关键词: {scan_result.get('keyword', '')}\n"
        description += f"发现负面舆情: {scan_result.get('negative_count', 0)} 条"
        
        event_id = self.local_calendar.add_event(
            event_type="scan",
            title=title,
            start_time=datetime.now().isoformat(),
            description=description,
            related_id=scan_result.get("id")
        )
        
        return event_id
    
    def add_complaint_event(self, complaint: Dict) -> int:
        """添加投诉事件"""
        title = f"投诉跟进 - {complaint.get('channel', '')}"
        description = f"投诉单号: {complaint.get('complaint_number', '')}\n"
        description += f"投诉状态: {complaint.get('status', '')}"
        
        # 设置 3 天后提醒
        reminder_time = (datetime.now() + timedelta(days=3)).isoformat()
        
        event_id = self.local_calendar.add_event(
            event_type="complaint",
            title=title,
            start_time=datetime.now().isoformat(),
            description=description,
            reminder_time=reminder_time,
            related_id=complaint.get("id")
        )
        
        return event_id
    
    def add_followup_event(self, negative_item: Dict) -> int:
        """添加跟进事件"""
        title = f"舆情跟进 - {negative_item.get('title', '')[:30]}"
        description = f"平台: {negative_item.get('platform', '')}\n"
        description += f"严重程度: {negative_item.get('severity', '')}"
        
        # 设置 7 天后提醒
        reminder_time = (datetime.now() + timedelta(days=7)).isoformat()
        
        event_id = self.local_calendar.add_event(
            event_type="followup",
            title=title,
            start_time=datetime.now().isoformat(),
            description=description,
            reminder_time=reminder_time,
            related_id=negative_item.get("id")
        )
        
        return event_id
    
    def sync_to_ics(self, filename: str = None) -> str:
        """同步到 iCalendar 文件"""
        events = self.local_calendar.get_unsynced_events()
        
        if not events:
            print("[信息] 没有待同步的事件")
            return None
        
        filepath = self.ics_generator.generate_ics(events, filename)
        
        # 标记为已同步
        for event in events:
            self.local_calendar.mark_synced(event["id"])
        
        print(f"[成功] 已生成 iCalendar 文件: {filepath}")
        return filepath
    
    def sync_to_windows(self) -> int:
        """同步到 Windows 日历"""
        if not self.windows_sync.available:
            print("[警告] Windows 日历同步不可用")
            return 0
        
        events = self.local_calendar.get_unsynced_events()
        success_count = 0
        
        for event in events:
            if self.windows_sync.sync_event(event):
                self.local_calendar.mark_synced(event["id"])
                success_count += 1
        
        print(f"[成功] 已同步 {success_count}/{len(events)} 个事件到 Windows 日历")
        return success_count
    
    def get_today_summary(self) -> Dict:
        """获取今日摘要"""
        today_events = self.local_calendar.get_today_events()
        
        summary = {
            "total": len(today_events),
            "by_type": {},
            "events": today_events
        }
        
        for event in today_events:
            event_type = event.get("event_type", "unknown")
            summary["by_type"][event_type] = summary["by_type"].get(event_type, 0) + 1
        
        return summary
    
    def get_upcoming_summary(self, days: int = 7) -> Dict:
        """获取未来摘要"""
        upcoming_events = self.local_calendar.get_upcoming_events(days)
        
        summary = {
            "total": len(upcoming_events),
            "by_type": {},
            "events": upcoming_events
        }
        
        for event in upcoming_events:
            event_type = event.get("event_type", "unknown")
            summary["by_type"][event_type] = summary["by_type"].get(event_type, 0) + 1
        
        return summary

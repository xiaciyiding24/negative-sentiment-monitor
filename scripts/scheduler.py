"""
任务调度器 - 定时扫描与增量监控
"""
import json
import subprocess
from typing import Dict, List, Optional
from pathlib import Path
from datetime import datetime, timedelta


class Scheduler:
    """任务调度器"""
    
    def __init__(self, config_path: str = "data/schedule_config.json"):
        """初始化调度器"""
        self.config_path = Path(config_path)
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config = self._load_config()
    
    def _load_config(self) -> Dict:
        """加载调度配置"""
        if self.config_path.exists():
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            "tasks": [],
            "notification": {
                "enabled": False,
                "webhook_url": "",
                "email": ""
            }
        }
    
    def _save_config(self):
        """保存调度配置"""
        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)
    
    def add_task(self, name: str, frequency: str, time: str = "09:00",
                day: int = None, platforms: List[str] = None,
                keywords: List[str] = None) -> Dict:
        """添加定时任务
        
        Args:
            name: 任务名称
            frequency: 频率(daily/weekly/biweekly/monthly)
            time: 执行时间(HH:MM)
            day: 星期几(0-6,仅 weekly)
            platforms: 平台列表
            keywords: 关键词列表
        
        Returns:
            任务配置
        """
        # 频率合法性校验，非法值尽早暴露
        valid_frequencies = {"daily", "weekly", "biweekly", "monthly"}
        if frequency not in valid_frequencies:
            raise ValueError(
                f"非法频率: {frequency}，支持 {sorted(valid_frequencies)}")

        task = {
            "id": self._generate_task_id(),
            "name": name,
            "frequency": frequency,
            "time": time,
            "day": day,
            "platforms": platforms or ["all"],
            "keywords": keywords or [],
            "enabled": True,
            "created_at": datetime.now().isoformat(),
            "last_run": None,
            "next_run": self._calculate_next_run(frequency, time, day)
        }
        
        self.config["tasks"].append(task)
        self._save_config()
        
        return task
    
    def remove_task(self, task_id: str) -> bool:
        """删除任务"""
        for i, task in enumerate(self.config["tasks"]):
            if task["id"] == task_id:
                self.config["tasks"].pop(i)
                self._save_config()
                return True
        return False
    
    def enable_task(self, task_id: str) -> bool:
        """启用任务"""
        task = self.get_task(task_id)
        if task:
            task["enabled"] = True
            self._save_config()
            return True
        return False
    
    def disable_task(self, task_id: str) -> bool:
        """禁用任务"""
        task = self.get_task(task_id)
        if task:
            task["enabled"] = False
            self._save_config()
            return True
        return False
    
    def get_task(self, task_id: str) -> Optional[Dict]:
        """获取任务"""
        for task in self.config["tasks"]:
            if task["id"] == task_id:
                return task
        return None
    
    def get_tasks(self, enabled_only: bool = False) -> List[Dict]:
        """获取任务列表"""
        tasks = self.config["tasks"]
        if enabled_only:
            tasks = [t for t in tasks if t.get("enabled", True)]
        return tasks
    
    def _calculate_next_run(self, frequency: str, time: str, day: int = None) -> str:
        """计算下次执行时间"""
        now = datetime.now()
        hour, minute = map(int, time.split(":"))
        
        if frequency == "daily":
            next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if next_run <= now:
                next_run += timedelta(days=1)
        
        elif frequency == "weekly":
            days_ahead = day - now.weekday()
            if days_ahead <= 0:
                days_ahead += 7
            next_run = now + timedelta(days=days_ahead)
            next_run = next_run.replace(hour=hour, minute=minute, second=0, microsecond=0)
        
        elif frequency == "biweekly":
            next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if next_run <= now:
                next_run += timedelta(days=14)
        
        elif frequency == "monthly":
            next_run = now.replace(day=1, hour=hour, minute=minute, second=0, microsecond=0)
            if next_run <= now:
                # 下个月
                if now.month == 12:
                    next_run = next_run.replace(year=now.year + 1, month=1)
                else:
                    next_run = next_run.replace(month=now.month + 1)
        
        else:
            next_run = now
        
        return next_run.isoformat()
    
    def install_windows_task(self, task_id: str) -> bool:
        """安装 Windows 任务计划程序
        
        使用 schtasks 命令创建定时任务
        """
        task = self.get_task(task_id)
        if not task:
            return False
        
        # 构建 schtasks 命令
        task_name = f"SentimentMonitor_{task['id']}"
        
        # 根据频率构建触发器
        if task["frequency"] == "daily":
            trigger = f"/SC DAILY /ST {task['time']}"
        elif task["frequency"] == "weekly":
            day_map = {0: "SUN", 1: "MON", 2: "TUE", 3: "WED", 4: "THU", 5: "FRI", 6: "SAT"}
            day_str = day_map.get(task.get("day", 1), "MON")
            trigger = f"/SC WEEKLY /D {day_str} /ST {task['time']}"
        elif task["frequency"] == "monthly":
            trigger = f"/SC MONTHLY /D 1 /ST {task['time']}"
        else:
            trigger = f"/SC DAILY /ST {task['time']}"
        
        # 构建命令
        script_path = Path(__file__).parent / "run_scan.py"
        command = f'schtasks /Create /TN "{task_name}" /TR "python {script_path} --task-id {task_id}" {trigger} /F'
        
        try:
            # 执行命令
            result = subprocess.run(command, shell=True, capture_output=True, text=True)
            if result.returncode == 0:
                print(f"[成功] Windows 任务已创建: {task_name}")
                return True
            else:
                print(f"[失败] 创建任务失败: {result.stderr}")
                return False
        except Exception as e:
            print(f"[错误] 创建任务异常: {e}")
            return False
    
    def uninstall_windows_task(self, task_id: str) -> bool:
        """卸载 Windows 任务计划程序"""
        task_name = f"SentimentMonitor_{task_id}"
        command = f'schtasks /Delete /TN "{task_name}" /F'
        
        try:
            result = subprocess.run(command, shell=True, capture_output=True, text=True)
            if result.returncode == 0:
                print(f"[成功] Windows 任务已删除: {task_name}")
                return True
            else:
                print(f"[失败] 删除任务失败: {result.stderr}")
                return False
        except Exception as e:
            print(f"[错误] 删除任务异常: {e}")
            return False
    
    def update_last_run(self, task_id: str):
        """更新最后执行时间"""
        task = self.get_task(task_id)
        if task:
            task["last_run"] = datetime.now().isoformat()
            task["next_run"] = self._calculate_next_run(
                task["frequency"], task["time"], task.get("day")
            )
            self._save_config()
    
    def _generate_task_id(self) -> str:
        """生成任务 ID"""
        import uuid
        return str(uuid.uuid4())[:8]
    
    def enable_notification(self, webhook_url: str = None, email: str = None):
        """启用通知"""
        self.config["notification"]["enabled"] = True
        if webhook_url:
            self.config["notification"]["webhook_url"] = webhook_url
        if email:
            self.config["notification"]["email"] = email
        self._save_config()
    
    def disable_notification(self):
        """禁用通知"""
        self.config["notification"]["enabled"] = False
        self._save_config()
    
    def send_notification(self, title: str, content: str):
        """发送通知：webhook 与邮件按配置并行分发，均未配置则跳过

        Returns:
            至少一个渠道发送成功返回 True
        """
        if not self.config["notification"]["enabled"]:
            return False

        sent = False
        webhook_url = self.config["notification"].get("webhook_url")
        if webhook_url:
            sent = self._send_webhook(webhook_url, title, content) or sent

        email_cfg = self.config["notification"].get("email")
        if email_cfg:
            sent = self._send_email(title, content) or sent

        return sent

    def _send_email(self, title: str, content: str) -> bool:
        """SMTP 邮件通知

        配置结构（schedule_config.json -> notification.email）:
        {"to": "a@x.com", "smtp_host": "smtp.x.com", "smtp_port": 465,
         "smtp_user": "...", "smtp_password": "...", "smtp_ssl": true}
        未配置完整时跳过并提示。
        """
        cfg = self.config["notification"].get("email")
        if isinstance(cfg, str):
            cfg = {"to": cfg}
        if not cfg or not cfg.get("to"):
            print("[提示] 邮件通知未配置收件人，跳过")
            return False
        missing = [k for k in ("smtp_host", "smtp_user", "smtp_password")
                   if not cfg.get(k)]
        if missing:
            print(f"[提示] 邮件通知缺少配置项 {missing}，跳过邮件发送")
            return False

        try:
            import smtplib
            from email.mime.text import MIMEText
            from email.header import Header

            msg = MIMEText(content, "plain", "utf-8")
            msg["Subject"] = Header(title, "utf-8")
            msg["From"] = cfg.get("smtp_user")
            msg["To"] = cfg["to"]

            port = int(cfg.get("smtp_port", 465))
            if cfg.get("smtp_ssl", True):
                server = smtplib.SMTP_SSL(cfg["smtp_host"], port, timeout=15)
            else:
                server = smtplib.SMTP(cfg["smtp_host"], port, timeout=15)
            try:
                server.login(cfg["smtp_user"], cfg["smtp_password"])
                server.sendmail(cfg.get("smtp_user"), [cfg["to"]],
                                msg.as_string())
            finally:
                server.quit()
            print(f"[成功] 邮件通知已发送: {title}")
            return True
        except Exception as e:
            print(f"[错误] 邮件发送异常: {e}")
            return False
    
    def _send_webhook(self, url: str, title: str, content: str) -> bool:
        """发送 webhook 通知（实现真实 HTTP 请求）"""
        try:
            import requests
            
            payload = {
                "msgtype": "markdown",
                "markdown": {
                    "title": title,
                    "text": f"## {title}\n\n{content}"
                }
            }
            
            response = requests.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 200:
                print(f"[成功] Webhook 通知已发送: {title}")
                return True
            else:
                print(f"[失败] Webhook 发送失败: {response.status_code}")
                return False
                
        except ImportError:
            print(f"[警告] requests 库未安装，无法发送 webhook")
            print(f"[通知] {title}: {content}")
            return False
        except Exception as e:
            print(f"[错误] Webhook 发送异常: {e}")
            return False


class IncrementalMonitor:
    """增量监控器"""
    
    def __init__(self, db):
        """初始化增量监控器"""
        self.db = db
    
    def get_new_items(self, platform: str, items: List[Dict]) -> List[Dict]:
        """获取新增条目(基于历史数据去重)
        
        Args:
            platform: 平台名称
            items: 本次扫描结果
        
        Returns:
            新增条目列表
        """
        # 获取历史 URL
        historical_urls = self._get_historical_urls(platform)
        
        # 过滤新增
        new_items = []
        for item in items:
            url = item.get("url", "")
            if url and url not in historical_urls:
                new_items.append(item)
        
        return new_items
    
    def _get_historical_urls(self, platform: str, days: int = 30) -> set:
        """获取历史 URL 集合（参数化查询防止 SQL 注入）"""
        # 查询最近 N 天的记录
        sql = """
            SELECT DISTINCT url FROM negative_items
            WHERE platform = ? AND created_at >= datetime('now', ?)
        """
        
        # 使用参数化查询，避免 SQL 注入
        days_param = f'-{days} days'
        results = self.db.fetchall(sql, (platform, days_param))
        return {row["url"] for row in results if row.get("url")}
    
    def mark_as_seen(self, items: List[Dict]):
        """标记为已见"""
        # 已在数据库中,无需额外操作
        pass


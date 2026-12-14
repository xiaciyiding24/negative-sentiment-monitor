"""
对话解析器 - 自然语言配置解析
"""
import re
from typing import Dict, List, Optional, Tuple


class DialogParser:
    """对话式配置解析器"""
    
    # 监控类型关键词映射
    TYPE_KEYWORDS = {
        "company": ["公司", "企业", "集团", "股份", "有限"],
        "person": ["高管", "CEO", "董事长", "总经理", "发言人", "创始人"],
        "product": ["产品", "型号", "品牌", "系列"],
        "keyword": ["关键词", "关键字", "话题", "标签"]
    }
    
    def __init__(self):
        """初始化解析器"""
        pass
    
    def parse_add_monitor(self, text: str) -> Optional[Dict]:
        """解析添加监控对象的对话
        
        示例输入:
        - "添加公司监控:阿里巴巴,别名:阿里,天猫,淘宝"
        - "监控高管:马云,关键词:阿里巴巴创始人"
        - "添加产品监控:iPhone 15,品牌:苹果"
        
        Returns:
            {"name": str, "type": str, "keywords": List[str], "aliases": List[str]}
        """
        # 提取类型
        monitor_type = self._extract_type(text)
        if not monitor_type:
            return None
        
        # 提取名称
        name = self._extract_name(text)
        if not name:
            return None
        
        # 提取关键词
        keywords = self._extract_keywords(text)
        if not keywords:
            keywords = [name]  # 默认使用名称作为关键词
        
        # 提取别名
        aliases = self._extract_aliases(text)
        
        return {
            "name": name,
            "type": monitor_type,
            "keywords": keywords,
            "aliases": aliases
        }
    
    def _extract_type(self, text: str) -> Optional[str]:
        """提取监控类型"""
        for type_name, keywords in self.TYPE_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text:
                    return type_name
        return "keyword"  # 默认为关键词类型
    
    def _extract_name(self, text: str) -> Optional[str]:
        """提取监控对象名称"""
        # 匹配冒号后的内容
        patterns = [
            r"监控[^:：]*[:：]\s*([^,，]+)",
            r"添加[^:：]*[:：]\s*([^,，]+)",
            r"对象[:：]\s*([^,，]+)"
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()
        return None
    
    def _extract_keywords(self, text: str) -> List[str]:
        """提取关键词列表"""
        keywords = []
        
        # 匹配关键词字段
        patterns = [
            r"关键词[:：]\s*([^,，;；]+)",
            r"关键字[:：]\s*([^,，;；]+)"
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                keyword_str = match.group(1).strip()
                # 分割多个关键词
                keywords.extend([k.strip() for k in re.split(r"[,，;；\s]+", keyword_str) if k.strip()])
        
        return keywords
    
    def _extract_aliases(self, text: str) -> List[str]:
        """提取别名列表"""
        aliases = []
        
        # 匹配别名字段
        patterns = [
            r"别名[:：]\s*([^,，;；]+)",
            r"简称[:：]\s*([^,，;；]+)"
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                alias_str = match.group(1).strip()
                # 分割多个别名
                aliases.extend([a.strip() for a in re.split(r"[,，;；\s]+", alias_str) if a.strip()])
        
        return aliases
    
    def parse_scan_command(self, text: str) -> Dict:
        """解析扫描命令
        
        示例输入:
        - "扫描全部平台"
        - "仅扫描微博和知乎"
        - "扫描 AI 问答平台"
        
        Returns:
            {"platforms": List[str], "scan_type": str}
        """
        # 提取平台
        platforms = self._extract_platforms(text)
        
        # 判断扫描类型
        scan_type = "full"  # full/partial/scheduled
        if "仅" in text or "只" in text:
            scan_type = "partial"
        elif "定时" in text or "周期" in text:
            scan_type = "scheduled"
        
        return {
            "platforms": platforms,
            "scan_type": scan_type
        }
    
    def _extract_platforms(self, text: str) -> List[str]:
        """提取平台列表"""
        platforms = []
        
        # 平台关键词映射
        platform_keywords = {
            "weibo": ["微博", "weibo"],
            "zhihu": ["知乎", "zhihu"],
            "wechat": ["微信", "公众号", "wechat"],
            "xiaohongshu": ["小红书", "redbook"],
            "douyin": ["抖音", "douyin"],
            "kuaishou": ["快手", "kuaishou"],
            "bilibili": ["B站", "bilibili", "哔哩哔哩"],
            "toutiao": ["今日头条", "头条", "toutiao"],
            "baijiahao": ["百家号", "baijiahao"],
            "doubao": ["豆包", "doubao"],
            "deepseek": ["DeepSeek", "deepseek"],
            "kimi": ["Kimi", "kimi"],
            "tieba": ["贴吧", "百度贴吧", "tieba"],
            "eastmoney": ["股吧", "东方财富", "eastmoney"],
            "xueqiu": ["雪球", "xueqiu"]
        }
        
        for platform, keywords in platform_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    platforms.append(platform)
                    break
        
        return platforms if platforms else ["all"]
    
    def parse_complaint_command(self, text: str) -> Dict:
        """解析投诉命令
        
        示例输入:
        - "对第 3 条负面舆情发起投诉"
        - "投诉微博上的负面内容"
        - "批量投诉所有紧急级别舆情"
        
        Returns:
            {"target": str, "mode": str, "filters": Dict}
        """
        # 提取目标
        target = "single"  # single/batch
        if "批量" in text or "所有" in text:
            target = "batch"
        
        # 提取模式
        mode = "auto"  # auto/manual
        if "手动" in text or "半自动" in text:
            mode = "manual"
        
        # 提取过滤条件
        filters = {}
        
        # 提取平台
        platforms = self._extract_platforms(text)
        if platforms and platforms != ["all"]:
            filters["platform"] = platforms[0]
        
        # 提取严重程度
        if "紧急" in text:
            filters["severity"] = "urgent"
        elif "严重" in text:
            filters["severity"] = "serious"
        
        # 提取 ID
        id_match = re.search(r"第\s*(\d+)\s*条", text)
        if id_match:
            filters["item_id"] = int(id_match.group(1))
        
        return {
            "target": target,
            "mode": mode,
            "filters": filters
        }
    
    def parse_schedule_command(self, text: str) -> Dict:
        """解析定时任务命令
        
        示例输入:
        - "每天上午 9 点扫描"
        - "每周一扫描一次"
        - "每月 1 号执行全平台扫描"
        
        Returns:
            {"frequency": str, "time": str, "day": str}
        """
        frequency = "daily"  # daily/weekly/biweekly/monthly
        
        if "每周" in text or "星期" in text:
            frequency = "weekly"
        elif "每半月" in text or "半个月" in text:
            frequency = "biweekly"
        elif "每月" in text:
            frequency = "monthly"
        
        # 提取时间
        time_match = re.search(r"(\d{1,2})[:：点]\s*(\d{1,2})?", text)
        time_str = "09:00"  # 默认时间
        if time_match:
            hour = time_match.group(1).zfill(2)
            minute = time_match.group(2).zfill(2) if time_match.group(2) else "00"
            time_str = f"{hour}:{minute}"
        
        # 提取星期几
        day = None
        day_match = re.search(r"星期([一二三四五六日天])", text)
        if day_match:
            day_map = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "日": 0, "天": 0}
            day = day_map.get(day_match.group(1))
        
        return {
            "frequency": frequency,
            "time": time_str,
            "day": day
        }
    
    def parse_query_command(self, text: str) -> Dict:
        """解析查询命令
        
        示例输入:
        - "查询今天的扫描结果"
        - "查看待处理的投诉"
        - "显示所有紧急负面舆情"
        
        Returns:
            {"query_type": str, "filters": Dict}
        """
        query_type = "scan_results"  # scan_results/complaints/negative_items
        filters = {}
        
        if "投诉" in text:
            query_type = "complaints"
            if "待处理" in text:
                filters["status"] = "pending"
            elif "处理中" in text:
                filters["status"] = "processing"
            elif "已解决" in text:
                filters["status"] = "resolved"
        elif "负面" in text or "舆情" in text:
            query_type = "negative_items"
            if "紧急" in text:
                filters["severity"] = "urgent"
            elif "严重" in text:
                filters["severity"] = "serious"
        
        # 提取时间范围
        if "今天" in text:
            filters["date"] = "today"
        elif "昨天" in text:
            filters["date"] = "yesterday"
        elif "本周" in text:
            filters["date"] = "this_week"
        elif "本月" in text:
            filters["date"] = "this_month"
        
        return {
            "query_type": query_type,
            "filters": filters
        }

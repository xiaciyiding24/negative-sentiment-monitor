"""
投诉文案生成器 - 自动生成精准投诉文案
集成清朗行动指引、平台特性适配、硬性错误检测
"""
import json
from typing import Dict, List, Optional, Tuple
from pathlib import Path
from datetime import datetime


class ComplaintGenerator:
    """投诉文案生成器"""
    
    def __init__(self, categories_path: str = "data/complaint_categories.json",
                 adapters_path: str = "data/platform_adapters.json"):
        """初始化生成器"""
        self.categories_path = Path(categories_path)
        self.adapters_path = Path(adapters_path)
        self.categories = self._load_json(self.categories_path)
        self.adapters = self._load_json(self.adapters_path)
    
    def _load_json(self, path: Path) -> Dict:
        """加载 JSON 配置"""
        if path.exists():
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def classify_content(self, content: str, title: str = "") -> Tuple[str, Dict]:
        """智能分类投诉内容
        
        基于清朗行动指引的8大分类：
        1. 虚假信息 - takedown_rate: 85%
        2. 诽谤诋毁 - takedown_rate: 80%
        3. 侵权信息 - takedown_rate: 90%
        4. 商业秘密泄露 - takedown_rate: 75%
        5. 商业诋毁 - takedown_rate: 70%
        6. 隐私侵犯 - takedown_rate: 95%
        7. 违法违规内容 - takedown_rate: 95%
        8. 商誉损害 - takedown_rate: 65%
        """
        text = f"{title} {content}".lower()
        
        # 兼容新旧配置格式
        categories_data = self.categories.get("categories", self.categories)
        priority_order = self.categories.get("priority_order", list(categories_data.keys()))
        
        for category_id in priority_order:
            category = categories_data.get(category_id, {})
            keywords = category.get("keywords", [])
            
            matched_keywords = [kw for kw in keywords if kw in text]
            
            if matched_keywords:
                return category_id, {
                    **category,
                    "id": category_id,
                    "matched_keywords": matched_keywords
                }
        
        # 默认返回商誉损害或第一个分类
        default_category = categories_data.get("reputation_damage", 
                                               list(categories_data.values())[0] if categories_data else {})
        return "reputation_damage", default_category
    
    def detect_factual_errors(self, content: str, company_data: Dict) -> List[str]:
        """检测硬性错误
        
        Args:
            content: 内容
            company_data: 公司客观数据
        
        Returns:
            错误列表
        """
        errors = []
        
        if not company_data:
            return errors
        
        import re
        
        for key, value in company_data.items():
            if not value:
                continue
            
            value_str = str(value)
            
            # 数值矛盾检测
            if "营收" in key or "收入" in key:
                numbers = re.findall(r'(\d+(?:\.\d+)?)\s*亿', content)
                if numbers:
                    content_value = float(numbers[0])
                    # 提取实际值
                    actual_match = re.search(r'(\d+(?:\.\d+)?)\s*亿', value_str)
                    if actual_match:
                        actual_value = float(actual_match.group(1))
                        if abs(content_value - actual_value) / actual_value > 0.3:
                            errors.append(f"{key}数据严重失实（声称{content_value}亿，实际{value_str}）")
            
            # 名称错误检测
            if "公司" in key or "名称" in key:
                if value_str not in content and any(x in content for x in ["XX", "某某", "某"]):
                    errors.append(f"公司名称不准确")
        
        return errors
    
    def generate(self, platform_id: str, negative_item: Dict,
                company_data: Dict = None, reporter_info: Dict = None,
                use_short: bool = True) -> Dict:
        """生成精准投诉文案
        
        Args:
            platform_id: 目标平台
            negative_item: 负面内容信息
            company_data: 公司客观数据
            reporter_info: 举报人信息
            use_short: 是否使用精简版（适配字数限制）
        
        Returns:
            {
                "text": str,  # 投诉文案
                "category": str,  # 投诉分类
                "category_id": str,
                "platform": str,
                "length": int,
                "max_length": int,
                "within_limit": bool,
                "legal_basis": str,
                "evidence": str,
                "errors_detected": List[str],
                "takedown_rate": float,
                "tips": List[str]
            }
        """
        # 1. 智能分类
        content = negative_item.get("content", "")
        title = negative_item.get("title", "")
        category_id, category_info = self.classify_content(content, title)
        
        # 2. 检测硬性错误
        errors = self.detect_factual_errors(content, company_data or {})
        
        # 3. 获取平台配置
        platform = self.adapters.get("platforms", {}).get(platform_id, {})
        max_length = platform.get("max_length", 2000)
        
        # 4. 构建投诉要素
        reason = self._build_reason(category_info, errors, negative_item)
        evidence = self._build_evidence(negative_item, company_data, errors)
        legal_basis = "；".join(category_info.get("regulatory_basis", [])[:3])
        
        # 5. 选择模板
        template_key = "template_short" if use_short and "template_short" in platform else "template_full"
        template = platform.get(template_key, "")
        
        # 6. 填充模板
        variables = {
            "url": negative_item.get("url", ""),
            "author": negative_item.get("author", ""),
            "publish_time": negative_item.get("publish_time", ""),
            "platform": platform.get("name", ""),
            "category": category_info.get("name", ""),
            "reason": reason,
            "evidence": evidence,
            "legal_basis": legal_basis,
            "reporter": (reporter_info or {}).get("name", ""),
            "phone": (reporter_info or {}).get("phone", ""),
            "email": (reporter_info or {}).get("email", ""),
            "date": datetime.now().strftime("%Y年%m月%d日")
        }
        
        try:
            text = template.format(**variables)
        except (KeyError, AttributeError):
            text = self._generate_fallback(platform, category_info, negative_item,
                                          company_data, errors, reporter_info)
        
        # 7. 检查字数限制
        within_limit = len(text) <= max_length
        
        # 8. 超限则生成精简版
        if not within_limit:
            text = self._generate_short(platform, category_info, negative_item,
                                       company_data, errors, reporter_info, max_length)
            within_limit = True
        
        return {
            "text": text,
            "category": category_info.get("name", ""),
            "category_id": category_id,
            "platform": platform.get("name", ""),
            "platform_id": platform_id,
            "length": len(text),
            "max_length": max_length,
            "within_limit": within_limit,
            "legal_basis": legal_basis,
            "evidence": evidence,
            "errors_detected": errors,
            "takedown_rate": platform.get("features", {}).get("takedown_rate", 0),
            "tips": platform.get("complaint_tips", [])
        }
    
    def _build_reason(self, category: Dict, errors: List[str],
                     negative_item: Dict) -> str:
        """构建投诉理由"""
        category_name = category.get("name", "")
        
        reason = f"该内容涉嫌{category_name}"
        
        if errors:
            reason += f"，存在硬性错误：{errors[0][:50]}"
        else:
            reason += "，内容严重失实"
        
        reason += "，已对我司商誉造成重大损害。"
        
        return reason
    
    def _build_evidence(self, negative_item: Dict, company_data: Dict,
                       errors: List[str]) -> str:
        """构建证据说明"""
        evidence_parts = []
        
        # 原文证据
        evidence_parts.append(f"原文链接：{negative_item.get('url', '无')}")
        
        # 硬性错误证据
        if errors:
            evidence_parts.append("硬性错误：" + "；".join(errors[:3]))
        
        # 公司客观数据
        if company_data:
            facts = []
            for key, value in list(company_data.items())[:3]:
                if value:
                    facts.append(f"{key}：{value}")
            if facts:
                evidence_parts.append("客观事实：" + "；".join(facts))
        
        return "\n".join(evidence_parts)
    
    def _generate_fallback(self, platform: Dict, category: Dict,
                          negative_item: Dict, company_data: Dict,
                          errors: List[str], reporter_info: Dict) -> str:
        """生成备用投诉文案"""
        reporter = (reporter_info or {}).get("name", "")
        phone = (reporter_info or {}).get("phone", "")
        
        return f"""举报对象：{negative_item.get('url', '')}
举报类型：{category.get('name', '')}
举报理由：{self._build_reason(category, errors, negative_item)}
事实依据：{self._build_evidence(negative_item, company_data, errors)}
法律依据：{'；'.join(category.get('regulatory_basis', [])[:3])}
诉求：请平台删除该内容并处理发布者。
举报人：{reporter} {phone}
日期：{datetime.now().strftime('%Y年%m月%d日')}"""
    
    def _generate_short(self, platform: Dict, category: Dict,
                       negative_item: Dict, company_data: Dict,
                       errors: List[str], reporter_info: Dict,
                       max_length: int) -> str:
        """生成精简版投诉文案（适配字数限制）"""
        reporter = (reporter_info or {}).get("name", "")
        phone = (reporter_info or {}).get("phone", "")
        
        # 核心要素：问题 + 证据 + 诉求
        reason_short = f"涉嫌{category.get('name', '')}"
        if errors:
            reason_short += f"，存在硬性错误"
        
        text = f"""举报：{negative_item.get('url', '')}
类型：{reason_short}
依据：{'；'.join(category.get('regulatory_basis', [])[:2])}
诉求：请删除并处理
举报人：{reporter} {phone}"""
        
        # 确保不超过限制
        if len(text) > max_length:
            text = f"""举报：{negative_item.get('url', '')}
问题：{category.get('name', '')}
诉求：请删除
举报人：{reporter}"""
        
        return text
    
    def generate_batch(self, negative_items: List[Dict],
                      company_data: Dict = None,
                      reporter_info: Dict = None) -> List[Dict]:
        """批量生成投诉方案
        
        Args:
            negative_items: 负面内容列表
            company_data: 公司客观数据
            reporter_info: 举报人信息
        
        Returns:
            投诉方案列表
        """
        results = []
        
        for item in negative_items:
            # 分类
            category_id, category_info = self.classify_content(
                item.get("content", ""), item.get("title", "")
            )
            
            # 生成文案（默认使用内容所在平台）
            platform_id = item.get("platform", "weibo")
            complaint = self.generate(
                platform_id=platform_id,
                negative_item=item,
                company_data=company_data,
                reporter_info=reporter_info
            )
            
            results.append({
                "negative_item": item,
                "category": category_info,
                "complaint": complaint,
                "priority": category_info.get("priority", 99),
                "takedown_rate": complaint.get("takedown_rate", 0)
            })
        
        # 按优先级排序
        results.sort(key=lambda x: (x["priority"], -x["takedown_rate"]))
        
        return results
    
    def get_elimination_strategy(self, negative_items: List[Dict],
                                company_data: Dict = None,
                                reporter_info: Dict = None) -> Dict:
        """获取快速消除舆情策略
        
        Args:
            negative_items: 负面内容列表
            company_data: 公司客观数据
            reporter_info: 举报人信息
        
        Returns:
            快速消除策略
        """
        batch_results = self.generate_batch(negative_items, company_data, reporter_info)
        
        strategy = {
            "total_items": len(negative_items),
            "urgent_items": [r for r in batch_results if r["priority"] <= 2],
            "high_success_items": [r for r in batch_results if r["takedown_rate"] >= 0.8],
            "recommended_order": [],
            "estimated_success_rate": 0,
            "estimated_time": "",
            "action_plan": []
        }
        
        # 推荐处理顺序
        for i, result in enumerate(batch_results[:10], 1):
            strategy["recommended_order"].append({
                "order": i,
                "title": result["negative_item"].get("title", "")[:50],
                "platform": result["negative_item"].get("platform", ""),
                "category": result["category"].get("name", ""),
                "takedown_rate": result["takedown_rate"],
                "action": f"投诉到{result['complaint'].get('platform', '未知平台')}"
            })
        
        # 估算成功率
        if batch_results:
            avg_rate = sum(r["takedown_rate"] for r in batch_results) / len(batch_results)
            strategy["estimated_success_rate"] = round(avg_rate * 100, 1)
        
        # 估算处理时间
        if len(negative_items) <= 5:
            strategy["estimated_time"] = "1-3天"
        elif len(negative_items) <= 20:
            strategy["estimated_time"] = "3-7天"
        else:
            strategy["estimated_time"] = "7-15天"
        
        # 行动计划
        strategy["action_plan"] = [
            "1. 立即处理紧急级别负面舆情（优先级1-2）",
            "2. 向内容所在平台发起直接投诉",
            "3. 同步向监管平台（网信办/12321）举报严重违规内容",
            "4. 跟踪投诉进度，及时补充材料",
            "5. 对未处理的投诉进行二次投诉或升级处理"
        ]
        
        return strategy

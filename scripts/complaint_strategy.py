"""
投诉策略引擎 - 智能选择最优投诉渠道和文案
基于内容特征、平台特性、历史成功率自动选择最佳投诉方案
"""
import json
import sys
from typing import Dict, List, Optional, Tuple
from pathlib import Path
from datetime import datetime

# 添加 scripts 目录到路径
sys.path.insert(0, str(Path(__file__).parent))
from fact_checker import FactChecker, EvidenceBuilder


class ComplaintStrategyEngine:
    """投诉策略引擎"""
    
    def __init__(self, categories_path: str = "data/complaint_categories_enhanced.json",
                 adapters_path: str = "data/platform_adapters.json"):
        """初始化策略引擎"""
        self.categories_path = Path(categories_path)
        self.adapters_path = Path(adapters_path)
        self.categories = self._load_json(self.categories_path)
        self.adapters = self._load_json(self.adapters_path)
        self.fact_checker = FactChecker()
    
    def _load_json(self, path: Path) -> Dict:
        """加载 JSON 配置"""
        if path.exists():
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def analyze_and_generate(self, negative_item: Dict, company_data: Dict = None,
                            reporter_info: Dict = None) -> Dict:
        """分析负面内容并生成最优投诉方案
        
        Args:
            negative_item: 负面内容信息
            company_data: 公司客观数据
            reporter_info: 举报人信息
            
        Returns:
            {
                "primary_plan": Dict,  # 主投诉方案
                "alternative_plans": List[Dict],  # 备选方案
                "multi_channel_strategy": Dict,  # 多渠道策略
                "estimated_success_rate": float,  # 预估成功率
                "action_steps": List[str]  # 行动步骤
            }
        """
        content = negative_item.get("content", "")
        title = negative_item.get("title", "")
        source_platform = negative_item.get("platform", "")
        
        # 1. 事实核实
        fact_check_result = self.fact_checker.check_all(content, company_data or {})
        
        # 2. 内容分类
        category_id, category_info = self._classify_content(content, title, fact_check_result)
        
        # 3. 选择最优投诉渠道
        best_platforms = self._select_best_platforms(
            source_platform, category_id, fact_check_result
        )
        
        # 4. 生成投诉文案
        primary_plan = self._generate_complaint_plan(
            platform_id=best_platforms[0],
            negative_item=negative_item,
            category_info=category_info,
            fact_check_result=fact_check_result,
            company_data=company_data,
            reporter_info=reporter_info
        )
        
        # 5. 生成备选方案
        alternative_plans = []
        for platform_id in best_platforms[1:3]:
            alt_plan = self._generate_complaint_plan(
                platform_id=platform_id,
                negative_item=negative_item,
                category_info=category_info,
                fact_check_result=fact_check_result,
                company_data=company_data,
                reporter_info=reporter_info
            )
            alternative_plans.append(alt_plan)
        
        # 6. 多渠道策略
        multi_channel_strategy = self._build_multi_channel_strategy(
            best_platforms, category_id, negative_item
        )
        
        # 7. 预估成功率
        estimated_success_rate = self._estimate_success_rate(
            category_info, best_platforms, fact_check_result
        )
        
        # 8. 生成行动步骤
        action_steps = self._generate_action_steps(
            primary_plan, alternative_plans, multi_channel_strategy
        )
        
        return {
            "primary_plan": primary_plan,
            "alternative_plans": alternative_plans,
            "multi_channel_strategy": multi_channel_strategy,
            "estimated_success_rate": estimated_success_rate,
            "action_steps": action_steps,
            "fact_check_result": fact_check_result
        }
    
    def _classify_content(self, content: str, title: str, 
                         fact_check_result: Dict) -> Tuple[str, Dict]:
        """智能分类内容"""
        text = f"{title} {content}".lower()
        
        # 优先检查是否有硬性错误（高置信度投诉）
        if fact_check_result.get("errors"):
            # 如果有事实错误，优先选择"网络谣言"或"虚假信息"分类
            for error in fact_check_result["errors"]:
                if error.get("severity") == "high":
                    return "rumor_disinformation", self.categories["categories"].get(
                        "rumor_disinformation", {}
                    )
        
        # 基于关键词匹配
        priority_order = self.categories.get("priority_order", [])
        
        for category_id in priority_order:
            category = self.categories["categories"].get(category_id, {})
            keywords = category.get("keywords", [])
            
            matched_keywords = [kw for kw in keywords if kw in text]
            
            if matched_keywords:
                # 计算匹配分数
                score = len(matched_keywords)
                
                # 检查子分类
                sub_category = self._match_sub_category(category, text)
                if sub_category:
                    category_info = {**category, "sub_category": sub_category}
                else:
                    category_info = {**category}
                
                category_info["id"] = category_id
                category_info["matched_keywords"] = matched_keywords
                category_info["match_score"] = score
                
                return category_id, category_info
        
        # 默认返回商誉损害
        return "reputation_damage", self.categories["categories"].get("reputation_damage", {})
    
    def _match_sub_category(self, category: Dict, text: str) -> Optional[Dict]:
        """匹配子分类"""
        sub_categories = category.get("sub_categories", [])
        
        for sub_cat in sub_categories:
            keywords = sub_cat.get("keywords", [])
            if any(kw in text for kw in keywords):
                return sub_cat
        
        return None
    
    def _select_best_platforms(self, source_platform: str, category_id: str,
                              fact_check_result: Dict) -> List[str]:
        """选择最优投诉平台"""
        platforms = self.adapters.get("platforms", {})
        platform_scores = []
        
        for platform_id, platform_info in platforms.items():
            score = 0
            
            # 1. 基础成功率
            takedown_rate = platform_info.get("features", {}).get("takedown_rate", 0)
            score += takedown_rate * 40
            
            # 2. 分类匹配度
            preferred_categories = platform_info.get("preferred_categories", [])
            if category_id in preferred_categories:
                score += 30
            
            # 3. 快速渠道加分
            if platform_info.get("features", {}).get("fast_channel"):
                score += 15
            
            # 4. 硬性错误加分（监管平台更重视）
            if fact_check_result.get("errors") and platform_id in ["cac", "12321"]:
                score += 20
            
            # 5. 来源平台优先（直接投诉最有效）
            if platform_id == source_platform:
                score += 25
            
            platform_scores.append((platform_id, score))
        
        # 按分数排序
        platform_scores.sort(key=lambda x: x[1], reverse=True)
        
        return [p[0] for p in platform_scores[:5]]
    
    def _generate_complaint_plan(self, platform_id: str, negative_item: Dict,
                                category_info: Dict, fact_check_result: Dict,
                                company_data: Dict, reporter_info: Dict) -> Dict:
        """生成投诉方案"""
        platform = self.adapters.get("platforms", {}).get(platform_id, {})
        max_length = platform.get("max_length", 2000)
        
        # 构建投诉要素
        category_name = category_info.get("name", "")
        reason = self._build_reason(category_info, fact_check_result, negative_item)
        evidence = EvidenceBuilder.build_for_complaint(
            negative_item.get("content", ""), company_data or {},
            fact_check_result.get("errors", []), platform_id
        )
        legal_basis = "；".join(category_info.get("regulatory_basis", [])[:3])
        
        # 选择模板
        use_short = max_length < 800
        template_key = "template_short" if use_short else "template_full"
        template = platform.get(template_key, "")
        
        # 填充模板
        variables = {
            "url": negative_item.get("url", ""),
            "author": negative_item.get("author", ""),
            "publish_time": negative_item.get("publish_time", ""),
            "platform": platform.get("name", ""),
            "category": category_name,
            "reason": reason,
            "reason_short": self._build_short_reason(category_info, fact_check_result),
            "evidence": evidence,
            "evidence_short": EvidenceBuilder.build_short_evidence(
                fact_check_result.get("errors", []), 100
            ),
            "legal_basis": legal_basis,
            "legal_short": "；".join(category_info.get("regulatory_basis", [])[:2]),
            "reporter": (reporter_info or {}).get("name", ""),
            "phone": (reporter_info or {}).get("phone", ""),
            "email": (reporter_info or {}).get("email", ""),
            "date": datetime.now().strftime("%Y年%m月%d日")
        }
        
        # 生成文案
        try:
            text = template.format(**variables)
        except (KeyError, AttributeError):
            text = self._generate_fallback_text(
                platform, category_info, negative_item, fact_check_result,
                company_data, reporter_info
            )
        
        # 检查字数
        within_limit = len(text) <= max_length
        if not within_limit:
            text = self._truncate_text(text, max_length)
            within_limit = True
        
        return {
            "platform_id": platform_id,
            "platform_name": platform.get("name", ""),
            "category_id": category_info.get("id", ""),
            "category_name": category_name,
            "text": text,
            "length": len(text),
            "max_length": max_length,
            "within_limit": within_limit,
            "legal_basis": legal_basis,
            "takedown_rate": platform.get("features", {}).get("takedown_rate", 0),
            "complaint_tips": platform.get("complaint_tips", []),
            "errors_detected": fact_check_result.get("errors", []),
            "confidence": fact_check_result.get("confidence", 0)
        }
    
    def _build_reason(self, category_info: Dict, fact_check_result: Dict,
                     negative_item: Dict) -> str:
        """构建投诉理由"""
        category_name = category_info.get("name", "")
        complaint_angle = category_info.get("complaint_angle", "")
        
        reason = f"该内容涉嫌{category_name}"
        
        # 添加事实错误
        errors = fact_check_result.get("errors", [])
        if errors:
            high_errors = [e for e in errors if e.get("severity") == "high"]
            if high_errors:
                error = high_errors[0]
                reason += f"，存在严重事实错误（{error.get('field', '')}：声称{error.get('actual', '')}，实际{error.get('expected', '')}）"
            else:
                reason += "，存在事实错误"
        else:
            reason += "，内容严重失实"
        
        reason += "，已对我司商誉造成重大损害。"
        
        return reason
    
    def _build_short_reason(self, category_info: Dict, fact_check_result: Dict) -> str:
        """构建简短投诉理由"""
        category_name = category_info.get("name", "")
        errors = fact_check_result.get("errors", [])
        
        if errors:
            return f"涉嫌{category_name}，存在事实错误"
        return f"涉嫌{category_name}"
    
    def _generate_fallback_text(self, platform: Dict, category_info: Dict,
                               negative_item: Dict, fact_check_result: Dict,
                               company_data: Dict, reporter_info: Dict) -> str:
        """生成备用文案"""
        reporter = (reporter_info or {}).get("name", "")
        phone = (reporter_info or {}).get("phone", "")
        
        return f"""举报对象：{negative_item.get('url', '')}
举报类型：{category_info.get('name', '')}
举报理由：{self._build_reason(category_info, fact_check_result, negative_item)}
事实依据：{EvidenceBuilder.build_for_complaint(negative_item.get('content', ''), company_data or {}, fact_check_result.get('errors', []), '')}
法律依据：{'；'.join(category_info.get('regulatory_basis', [])[:3])}
诉求：请平台删除该内容并处理发布者。
举报人：{reporter} {phone}
日期：{datetime.now().strftime('%Y年%m月%d日')}"""
    
    def _truncate_text(self, text: str, max_length: int) -> str:
        """截断文本到指定长度"""
        if len(text) <= max_length:
            return text
        
        # 保留核心要素
        lines = text.split('\n')
        result = []
        current_length = 0
        
        for line in lines:
            if current_length + len(line) + 1 <= max_length:
                result.append(line)
                current_length += len(line) + 1
            else:
                break
        
        return '\n'.join(result)
    
    def _build_multi_channel_strategy(self, platforms: List[str], category_id: str,
                                     negative_item: Dict) -> Dict:
        """构建多渠道投诉策略"""
        source_platform = negative_item.get("platform", "")
        
        strategy = {
            "phase_1": {
                "name": "直接投诉",
                "platforms": [],
                "goal": "向内容所在平台直接投诉"
            },
            "phase_2": {
                "name": "监管投诉",
                "platforms": [],
                "goal": "向监管平台举报严重违规内容"
            },
            "phase_3": {
                "name": "多渠道施压",
                "platforms": [],
                "goal": "扩大投诉范围，提高处理优先级"
            }
        }
        
        # Phase 1: 直接投诉
        if source_platform in platforms:
            strategy["phase_1"]["platforms"].append(source_platform)
        
        # Phase 2: 监管投诉
        for platform_id in ["cac", "12321"]:
            if platform_id in platforms:
                strategy["phase_2"]["platforms"].append(platform_id)
        
        # Phase 3: 多渠道施压
        for platform_id in platforms:
            if platform_id not in strategy["phase_1"]["platforms"] + strategy["phase_2"]["platforms"]:
                strategy["phase_3"]["platforms"].append(platform_id)
        
        return strategy
    
    def _estimate_success_rate(self, category_info: Dict, platforms: List[str],
                              fact_check_result: Dict) -> float:
        """预估投诉成功率"""
        if not platforms:
            return 0.0
        
        # 基础成功率（分类）
        base_rate = category_info.get("takedown_rate", 0.5)
        
        # 平台成功率
        platform_rates = []
        for platform_id in platforms[:3]:
            platform = self.adapters.get("platforms", {}).get(platform_id, {})
            rate = platform.get("features", {}).get("takedown_rate", 0.5)
            platform_rates.append(rate)
        
        avg_platform_rate = sum(platform_rates) / len(platform_rates) if platform_rates else 0.5
        
        # 硬性错误加成
        error_bonus = 0
        if fact_check_result.get("errors"):
            high_errors = [e for e in fact_check_result["errors"] if e.get("severity") == "high"]
            if high_errors:
                error_bonus = 0.15
            else:
                error_bonus = 0.08
        
        # 综合成功率
        success_rate = (base_rate * 0.4 + avg_platform_rate * 0.4 + error_bonus + 0.1)
        
        return min(0.95, round(success_rate, 2))
    
    def _generate_action_steps(self, primary_plan: Dict, alternative_plans: List[Dict],
                              multi_channel_strategy: Dict) -> List[str]:
        """生成行动步骤"""
        steps = []
        
        # Step 1: 证据准备
        steps.append("1. 准备证据材料")
        steps.append("   - 截图保存原文（带时间戳）")
        steps.append("   - 整理公司客观数据（官方公告、财报等）")
        if primary_plan.get("errors_detected"):
            steps.append("   - 标注事实错误点")
        
        # Step 2: 主投诉
        steps.append(f"2. 向{primary_plan.get('platform_name', '主平台')}发起投诉")
        steps.append("   - 使用生成的投诉文案")
        steps.append("   - 上传证据材料")
        
        # Step 3: 监管投诉
        if multi_channel_strategy.get("phase_2", {}).get("platforms"):
            platforms = multi_channel_strategy["phase_2"]["platforms"]
            platform_names = [self.adapters.get("platforms", {}).get(p, {}).get("name", p) for p in platforms]
            steps.append(f"3. 向监管平台举报（{'、'.join(platform_names)}）")
        
        # Step 4: 多渠道施压
        if multi_channel_strategy.get("phase_3", {}).get("platforms"):
            steps.append("4. 多渠道施压（可选）")
            steps.append("   - 向其他平台同步投诉")
        
        # Step 5: 跟踪
        steps.append("5. 跟踪投诉进度")
        steps.append("   - 记录投诉单号")
        steps.append("   - 定期查看处理状态")
        steps.append("   - 如未处理，进行二次投诉或升级")
        
        return steps


class QuickEliminationStrategy:
    """快速消除舆情策略"""
    
    def __init__(self, strategy_engine: ComplaintStrategyEngine):
        """初始化快速消除策略"""
        self.engine = strategy_engine
    
    def generate_strategy(self, negative_items: List[Dict], company_data: Dict = None,
                         reporter_info: Dict = None) -> Dict:
        """生成快速消除舆情策略
        
        Args:
            negative_items: 负面内容列表
            company_data: 公司客观数据
            reporter_info: 举报人信息
            
        Returns:
            {
                "total_items": int,
                "urgent_items": List[Dict],
                "batch_plans": List[Dict],
                "execution_order": List[Dict],
                "estimated_total_time": str,
                "estimated_success_rate": float,
                "action_summary": List[str]
            }
        """
        # 分析每条负面内容
        all_plans = []
        for item in negative_items:
            plan = self.engine.analyze_and_generate(item, company_data, reporter_info)
            all_plans.append({
                "negative_item": item,
                "plan": plan
            })
        
        # 按紧急程度排序
        urgent_items = []
        normal_items = []
        
        for plan_item in all_plans:
            item = plan_item["negative_item"]
            primary_plan = plan_item["plan"]["primary_plan"]
            
            # 判断紧急程度
            is_urgent = (
                primary_plan.get("errors_detected") and
                any(e.get("severity") == "high" for e in primary_plan["errors_detected"])
            ) or (
                primary_plan.get("takedown_rate", 0) >= 0.8
            )
            
            if is_urgent:
                urgent_items.append(plan_item)
            else:
                normal_items.append(plan_item)
        
        # 生成批量投诉方案
        batch_plans = self._generate_batch_plans(urgent_items + normal_items)
        
        # 执行顺序
        execution_order = self._determine_execution_order(urgent_items + normal_items)
        
        # 估算时间
        total_items = len(negative_items)
        estimated_time = self._estimate_time(total_items, len(urgent_items))
        
        # 估算成功率
        success_rates = [p["plan"]["estimated_success_rate"] for p in all_plans]
        avg_success_rate = sum(success_rates) / len(success_rates) if success_rates else 0
        
        # 行动摘要
        action_summary = self._generate_action_summary(
            total_items, len(urgent_items), estimated_time, avg_success_rate
        )
        
        return {
            "total_items": total_items,
            "urgent_items": [p["negative_item"] for p in urgent_items],
            "batch_plans": batch_plans,
            "execution_order": execution_order,
            "estimated_total_time": estimated_time,
            "estimated_success_rate": round(avg_success_rate, 2),
            "action_summary": action_summary
        }
    
    def _generate_batch_plans(self, plan_items: List[Dict]) -> List[Dict]:
        """生成批量投诉方案"""
        batch_plans = []
        
        for i, plan_item in enumerate(plan_items, 1):
            item = plan_item["negative_item"]
            plan = plan_item["plan"]
            primary = plan["primary_plan"]
            
            batch_plans.append({
                "order": i,
                "title": item.get("title", "")[:50],
                "platform": item.get("platform", ""),
                "category": primary.get("category_name", ""),
                "target_platform": primary.get("platform_name", ""),
                "takedown_rate": primary.get("takedown_rate", 0),
                "success_rate": plan.get("estimated_success_rate", 0),
                "has_errors": bool(plan.get("fact_check_result", {}).get("errors")),
                "text_preview": primary.get("text", "")[:100] + "..."
            })
        
        return batch_plans
    
    def _determine_execution_order(self, plan_items: List[Dict]) -> List[Dict]:
        """确定执行顺序"""
        # 按优先级排序：成功率 > 有硬性错误 > 平台响应速度
        def sort_key(item):
            plan = item["plan"]
            primary = plan["primary_plan"]
            
            success_rate = plan.get("estimated_success_rate", 0)
            has_errors = bool(plan.get("fact_check_result", {}).get("errors"))
            takedown_rate = primary.get("takedown_rate", 0)
            
            return (-success_rate, -int(has_errors), -takedown_rate)
        
        sorted_items = sorted(plan_items, key=sort_key)
        
        return [
            {
                "order": i + 1,
                "title": item["negative_item"].get("title", "")[:50],
                "platform": item["negative_item"].get("platform", ""),
                "action": f"投诉到{item['plan']['primary_plan'].get('platform_name', '未知平台')}",
                "success_rate": item["plan"].get("estimated_success_rate", 0)
            }
            for i, item in enumerate(sorted_items)
        ]
    
    def _estimate_time(self, total_items: int, urgent_count: int) -> str:
        """估算处理时间"""
        if total_items <= 3:
            return "1-2天"
        elif total_items <= 10:
            return "3-5天"
        elif total_items <= 20:
            return "5-7天"
        else:
            return "7-15天"
    
    def _generate_action_summary(self, total: int, urgent: int, 
                                time: str, success_rate: float) -> List[str]:
        """生成行动摘要"""
        summary = [
            f"共发现{total}条负面舆情，其中{urgent}条紧急",
            f"预估处理时间：{time}",
            f"预估成功率：{success_rate*100:.1f}%",
            "",
            "【执行建议】",
            "1. 优先处理紧急级别舆情（有硬性错误或高成功率）",
            "2. 向内容所在平台直接投诉（最有效）",
            "3. 同步向监管平台举报（网信办/12321）",
            "4. 跟踪投诉进度，及时补充材料",
            "5. 对未处理的投诉进行二次投诉或升级"
        ]
        
        return summary

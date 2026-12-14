"""
事实核实模块 - 硬性错误检测与证据链生成
用于检测负面内容中的事实错误，生成有力的投诉证据
"""
import re
import json
from typing import Dict, List, Optional, Tuple
from pathlib import Path
from datetime import datetime


class FactChecker:
    """事实核实器 - 检测硬性错误并生成证据链"""
    
    # 数值单位换算表
    UNIT_CONVERSIONS = {
        "亿": 100000000,
        "万": 10000,
        "千": 1000,
        "百万": 1000000,
        "千万": 10000000
    }
    
    # 常见数值模式
    NUMBER_PATTERNS = [
        (r'(\d+(?:\.\d+)?)\s*亿', "亿"),
        (r'(\d+(?:\.\d+)?)\s*万', "万"),
        (r'(\d+(?:\.\d+)?)\s*百万', "百万"),
        (r'(\d+(?:\.\d+)?)\s*千万', "千万"),
        (r'(\d+(?:\.\d+)?)\s*%', "%"),
        (r'(\d+(?:\.\d+)?)\s*元', "元"),
        (r'(\d+(?:\.\d+)?)\s*美元', "美元"),
        (r'(\d+(?:\.\d+)?)\s*人', "人")
    ]
    
    def __init__(self):
        """初始化事实核实器"""
        self.errors = []
        self.evidence_chain = []
    
    def check_all(self, content: str, company_data: Dict) -> Dict:
        """全面核实内容中的事实
        
        Args:
            content: 待核实内容
            company_data: 公司客观数据
            
        Returns:
            {
                "errors": List[str],  # 发现的错误
                "evidence_chain": List[Dict],  # 证据链
                "confidence": float,  # 置信度
                "suggestions": List[str]  # 投诉建议
            }
        """
        self.errors = []
        self.evidence_chain = []
        
        # 1. 数值矛盾检测
        self._check_numerical_contradictions(content, company_data)
        
        # 2. 名称错误检测
        self._check_name_errors(content, company_data)
        
        # 3. 时间错误检测
        self._check_time_errors(content, company_data)
        
        # 4. 状态错误检测
        self._check_status_errors(content, company_data)
        
        # 5. 逻辑矛盾检测
        self._check_logical_contradictions(content, company_data)
        
        # 6. 生成证据链
        self._build_evidence_chain(content, company_data)
        
        return {
            "errors": self.errors,
            "evidence_chain": self.evidence_chain,
            "confidence": self._calculate_confidence(),
            "suggestions": self._generate_suggestions()
        }
    
    def verify_against_sources(self, content: str, known_sources: List[Dict]) -> Dict:
        """将内容中的声明与已知权威来源进行比对验证
        
        Args:
            content: 待核实的内容文本
            known_sources: 已知来源列表，每项包含
                {"source_name", "content", "url", "platform"}
                
        Returns:
            {
                "verified_claims": List[Dict],
                "unverified_claims": List[Dict],
                "contradicted_claims": List[Dict],
                "confidence_score": float
            }
        """
        verified_claims = []
        unverified_claims = []
        contradicted_claims = []
        
        if not content:
            return {
                "verified_claims": [],
                "unverified_claims": [],
                "contradicted_claims": [],
                "confidence_score": 0.0,
            }
        
        # 从内容中提取可验证的声明
        claims = self._extract_verifiable_claims(content)
        
        if not claims or not known_sources:
            return {
                "verified_claims": [],
                "unverified_claims": [{"text": c, "reason": "无可参考来源"} for c in claims],
                "contradicted_claims": [],
                "confidence_score": 0.0,
            }
        
        for claim in claims:
            claim_lower = claim.lower()
            claim_keywords = set(re.findall(r'[\u4e00-\u9fff]{2,}', claim_lower))
            
            found_support = False
            found_contradiction = False
            supporting_source = ""
            
            for src in known_sources:
                src_content = src.get("content", "").lower()
                src_name = src.get("source_name", "未知")
                
                if not src_content:
                    continue
                
                src_keywords = set(re.findall(r'[\u4e00-\u9fff]{2,}', src_content))
                overlap = claim_keywords & src_keywords
                
                if len(overlap) < 2:
                    continue
                
                # 检查是否存在否定关系
                negation_patterns = [
                    "否认", "辟谣", "不实", "虚假", "并非如此",
                ]
                has_negation = any(neg in src_content for neg in negation_patterns)
                
                if has_negation:
                    found_contradiction = True
                    supporting_source = src_name
                elif len(overlap) >= 3:
                    found_support = True
                    supporting_source = src_name
            
            claim_record = {
                "text": claim,
                "keywords": list(claim_keywords)[:5],
            }
            
            if found_contradiction:
                claim_record["contradicted_by"] = supporting_source
                contradicted_claims.append(claim_record)
            elif found_support:
                claim_record["supported_by"] = supporting_source
                verified_claims.append(claim_record)
            else:
                unverified_claims.append(claim_record)
        
        # 计算置信度
        total = len(claims) if claims else 1
        confidence = 0.0
        if total > 0:
            verified_ratio = len(verified_claims) / total
            contradicted_ratio = len(contradicted_claims) / total
            confidence = max(0.0, min(1.0, verified_ratio * 0.8 - contradicted_ratio * 0.3 + 0.1))
        
        return {
            "verified_claims": verified_claims,
            "unverified_claims": unverified_claims,
            "contradicted_claims": contradicted_claims,
            "confidence_score": round(confidence, 3),
        }
    
    def assess_source_reliability(self, platform: str, author: str = "") -> str:
        """评估来源可靠度等级
        
        根据平台类型和作者身份返回可靠性等级。
        
        Args:
            platform: 平台名称
            author: 作者名称（可选）
            
        Returns:
            "very_high" (央媒), "high" (省级媒体), "medium" (商业媒体),
            "low" (自媒体), "unknown"
        """
        if not platform:
            return "unknown"
        
        platform_lower = platform.lower().strip()
        
        # 央媒 / 官方权威
        very_high_keywords = [
            "新华社", "新华网", "人民日报", "人民网", "央视", "中央电视",
            "中新", "中国新闻", "经济日报", "光明日报", "中国日报",
            "科技日报", "中国青年报", "参考消息", "环球时报", "求是",
            "中国政府", "国务院", "央行", "银保监", "证监会",
            "xinhua", "peoples_daily", "cctv", "chinanews",
        ]
        if any(kw in platform_lower for kw in very_high_keywords):
            return "very_high"
        
        # 省级媒体 / 知名财经媒体
        high_keywords = [
            "证券报", "证券时报", "证券日报", "第一财经", "21世纪",
            "财新", "经济观察", "界面", "澎湃",
            "南方", "新京", "北青", "华商", "齐鲁", "扬子",
            "钱江", "潇湘", "楚天", "现代快报",
            "china_securities", "securities", "yicai", "caixin",
        ]
        if any(kw in platform_lower for kw in high_keywords):
            return "high"
        
        # 商业媒体 / 主流门户
        medium_keywords = [
            "新浪", "网易", "腾讯", "搜狐", "凤凰", "头条",
            "百度", "搜狗", "360",
            "sina", "netease", "tencent", "sohu", "ifeng", "toutiao",
        ]
        if any(kw in platform_lower for kw in medium_keywords):
            return "medium"
        
        # 自媒体 / 个人
        low_keywords = [
            "微博", "微信", "公众号", "知乎", "小红书", "抖音",
            "快手", "B站", "bilibili", "百家号", "大鱼号",
            "雪球", "东方财富", "天天基金", "同花顺",
            "weibo", "wechat", "zhihu", "xiaohongshu", "douyin",
        ]
        if any(kw in platform_lower for kw in low_keywords):
            return "low"
        
        # 作者辅助判断
        if author:
            author_lower = author.lower()
            if any(title in author_lower for title in ["记者", "编辑", "通讯员"]):
                return "medium"
        
        return "unknown"
    
    def _extract_verifiable_claims(self, content: str) -> List[str]:
        """从内容中提取可验证的事实性声明
        
        提取包含数值、日期、机构名等具体信息的句子。
        
        Args:
            content: 待分析内容
            
        Returns:
            可验证声明列表
        """
        claims = []
        sentences = re.split(r'[。！？!?]', content)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 8:
                continue
            
            has_number = bool(re.search(r'\d+', sentence))
            has_date = bool(re.search(r'\d{4}年|\d{1,2}月|\d{1,2}日', sentence))
            has_amount = bool(re.search(r'\d+(?:\.\d+)?\s*(?:亿|万|百万|千万|元|%|美元)', sentence))
            has_name = bool(re.search(r'(?:公司|集团|基金|银行|证券|保险|机构)', sentence))
            has_event = bool(re.search(r'(?:宣布|公布|披露|发布|通报|确认|否认)', sentence))
            
            if has_number or has_date or has_amount or has_name or has_event:
                clean = sentence.strip(" \t\n\r,，、;；:：")
                if len(clean) >= 8:
                    claims.append(clean)
        
        return claims[:20]
    
    def _check_numerical_contradictions(self, content: str, company_data: Dict):
        """检测数值矛盾"""
        if not company_data:
            return
        
        # 提取内容中的数值
        content_numbers = self._extract_numbers(content)
        
        # 与公司数据对比
        for key, value in company_data.items():
            if not value:
                continue
            
            value_str = str(value)
            
            # 匹配数值类字段
            if any(keyword in key for keyword in ["营收", "收入", "利润", "资产", "负债", "市值", "股价", "估值"]):
                expected_numbers = self._extract_numbers(value_str)
                
                for expected in expected_numbers:
                    for content_num in content_numbers:
                        # 检查单位是否匹配
                        if expected["unit"] == content_num["unit"]:
                            # 计算偏差
                            if expected["value"] > 0:
                                deviation = abs(content_num["value"] - expected["value"]) / expected["value"]
                                
                                if deviation > 0.3:  # 偏差超过30%
                                    self.errors.append({
                                        "type": "numerical_contradiction",
                                        "field": key,
                                        "expected": f"{expected['value']}{expected['unit']}",
                                        "actual": f"{content_num['value']}{content_num['unit']}",
                                        "deviation": f"{deviation*100:.1f}%",
                                        "severity": "high" if deviation > 0.5 else "medium"
                                    })
    
    def _extract_numbers(self, text: str) -> List[Dict]:
        """从文本中提取数值"""
        numbers = []
        
        for pattern, unit in self.NUMBER_PATTERNS:
            matches = re.finditer(pattern, text)
            for match in matches:
                try:
                    value = float(match.group(1))
                    numbers.append({
                        "value": value,
                        "unit": unit,
                        "text": match.group(0),
                        "position": match.start()
                    })
                except ValueError:
                    continue
        
        return numbers
    
    def _check_name_errors(self, content: str, company_data: Dict):
        """检测名称错误"""
        if not company_data:
            return
        
        # 获取公司名称相关数据
        company_names = []
        for key, value in company_data.items():
            if value and ("公司" in key or "名称" in key or "品牌" in key):
                company_names.append(str(value))
        
        if not company_names:
            return
        
        # 检查是否存在错误指代
        error_indicators = ["XX公司", "某某公司", "某公司", "该公司", "这家企业"]
        
        for indicator in error_indicators:
            if indicator in content:
                # 如果内容用模糊指代，而实际有明确公司名
                self.errors.append({
                    "type": "name_error",
                    "field": "公司名称",
                    "expected": company_names[0],
                    "actual": indicator,
                    "severity": "low",
                    "note": "内容使用模糊指代，可能存在误导"
                })
    
    def _check_time_errors(self, content: str, company_data: Dict):
        """检测时间错误"""
        if not company_data:
            return
        
        # 提取内容中的时间
        time_patterns = [
            (r'(\d{4})年', "year"),
            (r'(\d{4})-(\d{1,2})', "year_month"),
            (r'(\d{4})年(\d{1,2})月', "year_month"),
            (r'去年|前年|今年', "relative_year")
        ]
        
        for key, value in company_data.items():
            if not value:
                continue
            
            value_str = str(value)
            
            # 匹配时间类字段
            if any(keyword in key for keyword in ["成立", "上市", "注册", "创立"]):
                # 提取公司数据中的年份
                expected_year_match = re.search(r'(\d{4})', value_str)
                if expected_year_match:
                    expected_year = int(expected_year_match.group(1))
                    
                    # 检查内容中的年份
                    for pattern, _ in time_patterns:
                        matches = re.finditer(pattern, content)
                        for match in matches:
                            try:
                                year = int(match.group(1))
                                if abs(year - expected_year) > 2:  # 年份偏差超过2年
                                    self.errors.append({
                                        "type": "time_error",
                                        "field": key,
                                        "expected": f"{expected_year}年",
                                        "actual": f"{year}年",
                                        "severity": "medium"
                                    })
                            except (ValueError, IndexError):
                                continue
    
    def _check_status_errors(self, content: str, company_data: Dict):
        """检测状态错误"""
        if not company_data:
            return
        
        # 状态关键词映射
        negative_status = ["破产", "倒闭", "跑路", "失联", "被查封", "被吊销", "退市", "清算"]
        positive_status = ["上市", "盈利", "增长", "扩张", "获奖", "认证"]
        
        content_lower = content.lower()
        
        for key, value in company_data.items():
            if not value:
                continue
            
            value_str = str(value).lower()
            
            # 检查状态矛盾
            if "状态" in key or "经营" in key:
                # 如果公司数据是正面状态，但内容是负面状态
                if any(p in value_str for p in positive_status):
                    for n in negative_status:
                        if n in content_lower:
                            self.errors.append({
                                "type": "status_error",
                                "field": key,
                                "expected": "正常经营",
                                "actual": f"声称{n}",
                                "severity": "high",
                                "note": f"公司实际状态为{value_str}，内容声称{n}严重失实"
                            })
    
    def _check_logical_contradictions(self, content: str, company_data: Dict):
        """检测逻辑矛盾"""
        if not company_data:
            return
        
        # 检查营收与利润的逻辑关系
        revenue = None
        profit = None
        
        for key, value in company_data.items():
            if value and "营收" in key:
                revenue = self._parse_number(str(value))
            elif value and "利润" in key:
                profit = self._parse_number(str(value))
        
        if revenue and profit:
            # 利润率合理性检查
            if profit > 0 and revenue > 0:
                profit_rate = profit / revenue
                
                # 提取内容中的利润率
                rate_pattern = r'利润率[^\d]*(\d+(?:\.\d+)?)\s*%'
                rate_match = re.search(rate_pattern, content)
                if rate_match:
                    claimed_rate = float(rate_match.group(1)) / 100
                    if abs(claimed_rate - profit_rate) / profit_rate > 0.5:
                        self.errors.append({
                            "type": "logical_contradiction",
                            "field": "利润率",
                            "expected": f"{profit_rate*100:.1f}%",
                            "actual": f"{claimed_rate*100:.1f}%",
                            "severity": "medium"
                        })
    
    def _parse_number(self, text: str) -> Optional[float]:
        """解析数值"""
        for pattern, unit in self.NUMBER_PATTERNS:
            match = re.search(pattern, text)
            if match:
                try:
                    value = float(match.group(1))
                    # 单位换算
                    if unit in self.UNIT_CONVERSIONS:
                        value *= self.UNIT_CONVERSIONS[unit]
                    return value
                except ValueError:
                    continue
        return None
    
    def _build_evidence_chain(self, content: str, company_data: Dict,
                              known_sources: List[Dict] = None):
        """构建证据链
        
        Args:
            content: 原文内容
            company_data: 公司客观数据
            known_sources: 已知权威来源列表（可选），传入后自动进行来源交叉验证
        """
        # 基础证据
        self.evidence_chain.append({
            "type": "content_snapshot",
            "description": "原文内容快照",
            "content": content[:500] + "..." if len(content) > 500 else content,
            "timestamp": datetime.now().isoformat()
        })
        
        # 公司客观数据证据
        if company_data:
            facts = []
            for key, value in company_data.items():
                if value:
                    facts.append(f"{key}: {value}")
            
            if facts:
                self.evidence_chain.append({
                    "type": "company_facts",
                    "description": "公司客观数据",
                    "facts": facts[:10],
                    "source": "公司官方披露"
                })
        
        # 错误证据
        for error in self.errors:
            self.evidence_chain.append({
                "type": "factual_error",
                "description": f"事实错误: {error['type']}",
                "field": error.get("field", ""),
                "expected": error.get("expected", ""),
                "actual": error.get("actual", ""),
                "severity": error.get("severity", "low")
            })
        
        # 来源验证证据（当提供已知来源时）
        if known_sources:
            try:
                source_result = self.verify_against_sources(content, known_sources)
                
                # 来源验证摘要
                self.evidence_chain.append({
                    "type": "source_verification",
                    "description": "跨源验证结果",
                    "verified_count": len(source_result.get("verified_claims", [])),
                    "unverified_count": len(source_result.get("unverified_claims", [])),
                    "contradicted_count": len(source_result.get("contradicted_claims", [])),
                    "confidence_score": source_result.get("confidence_score", 0.0),
                })
                
                # 被矛盾的声明作为高优先级证据
                for claim in source_result.get("contradicted_claims", []):
                    self.evidence_chain.append({
                        "type": "source_contradiction",
                        "description": f"权威来源矛盾: {claim.get('text', '')[:80]}",
                        "claim_text": claim.get("text", ""),
                        "contradicted_by": claim.get("contradicted_by", ""),
                        "severity": "high",
                    })
                
                # 已验证的声明作为正面证据
                for claim in source_result.get("verified_claims", []):
                    self.evidence_chain.append({
                        "type": "source_confirmed",
                        "description": f"权威来源确认: {claim.get('text', '')[:80]}",
                        "claim_text": claim.get("text", ""),
                        "supported_by": claim.get("supported_by", ""),
                    })
            except Exception:
                # 来源验证失败不阻断证据链构建
                self.evidence_chain.append({
                    "type": "source_verification_error",
                    "description": "来源交叉验证过程出现异常",
                    "severity": "low",
                })
    
    def _calculate_confidence(self) -> float:
        """计算置信度"""
        if not self.errors:
            return 0.0
        
        # 基于错误数量和严重程度计算置信度
        severity_weights = {
            "high": 0.4,
            "medium": 0.2,
            "low": 0.1
        }
        
        total_weight = 0
        for error in self.errors:
            severity = error.get("severity", "low")
            total_weight += severity_weights.get(severity, 0.1)
        
        # 置信度上限为0.95
        return min(0.95, total_weight)
    
    def _generate_suggestions(self) -> List[str]:
        """生成投诉建议"""
        suggestions = []
        
        if not self.errors:
            suggestions.append("未发现明显硬性错误，建议从其他角度投诉")
            return suggestions
        
        # 按严重程度排序
        high_errors = [e for e in self.errors if e.get("severity") == "high"]
        medium_errors = [e for e in self.errors if e.get("severity") == "medium"]
        low_errors = [e for e in self.errors if e.get("severity") == "low"]
        
        if high_errors:
            suggestions.append(f"发现{len(high_errors)}处严重事实错误，建议重点强调")
            suggestions.append("投诉角度：虚假信息/网络谣言")
        
        if medium_errors:
            suggestions.append(f"发现{len(medium_errors)}处中度事实错误")
        
        if low_errors:
            suggestions.append(f"发现{len(low_errors)}处轻微错误，可作为辅助证据")
        
        suggestions.append("建议在投诉中明确指出具体错误点，提供官方数据对比")
        
        return suggestions
    
    def generate_evidence_text(self) -> str:
        """生成证据文本（用于投诉文案）"""
        if not self.errors:
            return ""
        
        evidence_parts = ["【事实错误】"]
        
        for i, error in enumerate(self.errors[:5], 1):
            field = error.get("field", "未知")
            expected = error.get("expected", "")
            actual = error.get("actual", "")
            
            if expected and actual:
                evidence_parts.append(f"{i}. {field}：声称{actual}，实际{expected}")
        
        return "\n".join(evidence_parts)


class EvidenceBuilder:
    """证据链构建器"""
    
    @staticmethod
    def build_for_complaint(content: str, company_data: Dict, 
                          errors: List[Dict], platform: str) -> str:
        """为投诉构建证据文本
        
        Args:
            content: 原文内容
            company_data: 公司数据
            errors: 检测到的错误
            platform: 目标平台
            
        Returns:
            格式化的证据文本
        """
        evidence_parts = []
        
        # 1. 原文证据
        if len(content) > 200:
            evidence_parts.append(f"原文摘要：{content[:200]}...")
        else:
            evidence_parts.append(f"原文内容：{content}")
        
        # 2. 事实错误证据
        if errors:
            error_text = "【事实错误】\n"
            for i, error in enumerate(errors[:3], 1):
                field = error.get("field", "")
                expected = error.get("expected", "")
                actual = error.get("actual", "")
                if expected and actual:
                    error_text += f"{i}. {field}：声称{actual}，实际{expected}\n"
            evidence_parts.append(error_text)
        
        # 3. 公司客观数据
        if company_data:
            facts_text = "【客观事实】\n"
            count = 0
            for key, value in company_data.items():
                if value and count < 5:
                    facts_text += f"- {key}：{value}\n"
                    count += 1
            evidence_parts.append(facts_text)
        
        return "\n\n".join(evidence_parts)
    
    @staticmethod
    def build_short_evidence(errors: List[Dict], max_length: int = 100) -> str:
        """构建简短证据（适配字数限制）"""
        if not errors:
            return "内容严重失实"
        
        # 取最重要的错误
        high_errors = [e for e in errors if e.get("severity") == "high"]
        if high_errors:
            error = high_errors[0]
            field = error.get("field", "")
            expected = error.get("expected", "")
            actual = error.get("actual", "")
            if expected and actual:
                text = f"{field}错误：声称{actual}，实际{expected}"
                if len(text) <= max_length:
                    return text
        
        return "存在事实错误"

"""
情感分析引擎 - 基于规则引擎 + 情感词典
"""
import json
import re
from typing import List, Dict, Tuple
from pathlib import Path


class SentimentAnalyzer:
    """情感分析器"""
    
    # 误报过滤兜底指标（词典中 false_positive_indicators 缺失时仍生效）
    DEFAULT_FALSE_POSITIVE_INDICATORS = [
        "感谢", "赞扬", "好评", "支持", "肯定", "认可",
        "优秀", "卓越", "出色", "完美", "满意"
    ]

    def __init__(self, dict_path: str = "data/sentiment_dict.json"):
        """初始化情感分析器"""
        self.dict_path = Path(dict_path)
        self.sentiment_dict = self._load_dict()
        self.negative_words = set(self.sentiment_dict.get("negative_words", []))
        self.positive_words = set(self.sentiment_dict.get("positive_words", []))
        self.severity_keywords = self.sentiment_dict.get("severity_keywords", {})
        # 误报过滤指标：以词典为准，与内置兜底合并
        self.false_positive_indicators = list(set(
            self.DEFAULT_FALSE_POSITIVE_INDICATORS
            + list(self.sentiment_dict.get("false_positive_indicators", []))
        ))
    
    def _load_dict(self) -> Dict:
        """加载情感词典"""
        if self.dict_path.exists():
            with open(self.dict_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {"negative_words": [], "positive_words": [], "severity_keywords": {}}
    
    def analyze(self, text: str, target_keywords: List[str] = None) -> Dict:
        """分析文本情感
        
        Args:
            text: 待分析文本
            target_keywords: 目标关键词(公司名/产品名等)
        
        Returns:
            {
                "sentiment_score": float,  # 情感得分(-1到1)
                "is_negative": bool,       # 是否负面
                "severity": str,           # 严重程度(normal/serious/urgent)
                "matched_negative": List[str],  # 匹配的负面词
                "matched_positive": List[str],  # 匹配的正面词
                "matched_keywords": List[str]   # 匹配的目标关键词
            }
        """
        # 提取匹配的词汇
        matched_negative = self._match_words(text, self.negative_words)
        matched_positive = self._match_words(text, self.positive_words)
        matched_keywords = self._match_words(text, set(target_keywords or []))
        
        # 计算情感得分
        sentiment_score = self._calculate_score(matched_negative, matched_positive)
        
        # 判断是否负面（传入原始文本用于误报过滤）
        is_negative = self._is_negative(
            sentiment_score, matched_negative, matched_keywords, text,
            positive=matched_positive
        )
        
        # 判断严重程度
        severity = self._determine_severity(text, matched_negative, sentiment_score)
        
        return {
            "sentiment_score": sentiment_score,
            "is_negative": is_negative,
            "severity": severity,
            "matched_negative": matched_negative,
            "matched_positive": matched_positive,
            "matched_keywords": matched_keywords
        }
    
    def _match_words(self, text: str, words: set) -> List[str]:
        """匹配词汇"""
        matched = []
        for word in words:
            if word in text:
                matched.append(word)
        return matched
    
    def _calculate_score(self, negative: List[str], positive: List[str]) -> float:
        """计算情感得分
        
        得分范围: -1(极度负面) 到 1(极度正面)
        """
        neg_count = len(negative)
        pos_count = len(positive)
        
        if neg_count == 0 and pos_count == 0:
            return 0.0
        
        # 简单加权计算
        score = (pos_count - neg_count) / (pos_count + neg_count + 1)
        return round(score, 2)
    
    def _is_negative(self, score: float, negative: List[str], keywords: List[str],
                     text: str = "", positive: List[str] = None) -> bool:
        """判断是否负面

        规则:
        1. 情感得分 < -0.2
        2. 匹配到负面词且匹配到目标关键词
        3. 负面词数量 > 正面词数量
        4. 误报过滤：排除包含误报指标词的情况
        """
        # 在原始文本中检查误报指标（而不是在负面词列表中）
        text_to_check = text if text else " ".join(negative)
        has_false_positive = any(
            indicator in text_to_check
            for indicator in self.false_positive_indicators
        )

        if score < -0.2:
            return not has_false_positive

        if negative and keywords:
            return not has_false_positive

        if len(negative) > len(positive or []):
            return not has_false_positive

        return False

    # 负面词命中数量达到该值时，即使无严重度关键词也升级为 serious
    SERIOUS_NEGATIVE_COUNT_THRESHOLD = 5
    # 负面词命中数量达到该值且情感得分偏负时，升级为 serious
    SERIOUS_SCORE_THRESHOLD = -0.3

    def _determine_severity(self, text: str, matched_negative: List[str],
                            sentiment_score: float = 0.0) -> str:
        """判断严重程度

        优先级: 紧急关键词 > 严重关键词 > 负面词密度分档

        Returns:
            "normal" / "serious" / "urgent"
        """
        # 检查紧急关键词
        urgent_keywords = self.severity_keywords.get("urgent", [])
        for keyword in urgent_keywords:
            if keyword in text:
                return "urgent"

        # 检查严重关键词
        serious_keywords = self.severity_keywords.get("serious", [])
        for keyword in serious_keywords:
            if keyword in text:
                return "serious"

        # 根据负面词数量与情感得分分档：
        # 大量负面词聚集，或负面词较多且整体情绪偏负，视为严重
        if len(matched_negative) >= self.SERIOUS_NEGATIVE_COUNT_THRESHOLD:
            return "serious"
        if (len(matched_negative) >= 3
                and sentiment_score <= self.SERIOUS_SCORE_THRESHOLD):
            return "serious"

        return "normal"
    
    def batch_analyze(self, texts: List[str], target_keywords: List[str] = None) -> List[Dict]:
        """批量分析"""
        return [self.analyze(text, target_keywords) for text in texts]
    
    def filter_negative(self, items: List[Dict], target_keywords: List[str] = None) -> List[Dict]:
        """过滤负面舆情
        
        Args:
            items: [{"title": str, "content": str, ...}]
            target_keywords: 目标关键词
        
        Returns:
            负面舆情列表,带有情感分析结果
        """
        negative_items = []
        
        for item in items:
            text = f"{item.get('title', '')} {item.get('content', '')}"
            analysis = self.analyze(text, target_keywords)
            
            if analysis["is_negative"]:
                item["sentiment_analysis"] = analysis
                negative_items.append(item)
        
        return negative_items


class KeywordMatcher:
    """关键词匹配器"""
    
    def __init__(self):
        """初始化匹配器"""
        pass
    
    def match(self, text: str, keywords: List[str], 
              use_regex: bool = False, use_boolean: bool = False) -> Dict:
        """匹配关键词
        
        Args:
            text: 待匹配文本
            keywords: 关键词列表
            use_regex: 是否使用正则表达式
            use_boolean: 是否使用布尔逻辑(AND/OR)
        
        Returns:
            {
                "matched": bool,
                "matched_keywords": List[str],
                "match_count": int,
                "match_positions": List[Tuple[int, int]]
            }
        """
        if use_regex:
            return self._match_regex(text, keywords)
        elif use_boolean:
            return self._match_boolean(text, keywords)
        else:
            return self._match_simple(text, keywords)
    
    def _match_simple(self, text: str, keywords: List[str]) -> Dict:
        """简单匹配(任一关键词命中)"""
        matched_keywords = []
        match_positions = []
        
        for keyword in keywords:
            if keyword in text:
                matched_keywords.append(keyword)
                # 查找所有匹配位置
                start = 0
                while True:
                    pos = text.find(keyword, start)
                    if pos == -1:
                        break
                    match_positions.append((pos, pos + len(keyword)))
                    start = pos + 1
        
        return {
            "matched": len(matched_keywords) > 0,
            "matched_keywords": matched_keywords,
            "match_count": len(matched_keywords),
            "match_positions": match_positions
        }
    
    def _match_regex(self, text: str, patterns: List[str]) -> Dict:
        """正则表达式匹配"""
        matched_keywords = []
        match_positions = []
        
        for pattern in patterns:
            try:
                for match in re.finditer(pattern, text):
                    matched_keywords.append(match.group())
                    match_positions.append((match.start(), match.end()))
            except re.error as e:
                print(f"[警告] 正则表达式错误: {pattern}, {e}")
        
        return {
            "matched": len(matched_keywords) > 0,
            "matched_keywords": matched_keywords,
            "match_count": len(matched_keywords),
            "match_positions": match_positions
        }
    
    def _match_boolean(self, text: str, keywords: List[str]) -> Dict:
        """布尔逻辑匹配
        
        支持:
        - AND: "关键词1 AND 关键词2"
        - OR: "关键词1 OR 关键词2"
        - NOT: "NOT 关键词"
        """
        matched_keywords = []
        match_positions = []
        
        for keyword_expr in keywords:
            # 解析布尔表达式
            if " AND " in keyword_expr:
                # AND 逻辑
                parts = keyword_expr.split(" AND ")
                if all(part.strip() in text for part in parts):
                    matched_keywords.append(keyword_expr)
                    # 记录所有部分的位置
                    for part in parts:
                        part = part.strip()
                        start = 0
                        while True:
                            pos = text.find(part, start)
                            if pos == -1:
                                break
                            match_positions.append((pos, pos + len(part)))
                            start = pos + 1
            
            elif " OR " in keyword_expr:
                # OR 逻辑
                parts = keyword_expr.split(" OR ")
                if any(part.strip() in text for part in parts):
                    matched_keywords.append(keyword_expr)
                    # 记录匹配的部分位置
                    for part in parts:
                        part = part.strip()
                        if part in text:
                            start = 0
                            while True:
                                pos = text.find(part, start)
                                if pos == -1:
                                    break
                                match_positions.append((pos, pos + len(part)))
                                start = pos + 1
            
            elif keyword_expr.startswith("NOT "):
                # NOT 逻辑
                keyword = keyword_expr[4:].strip()
                if keyword not in text:
                    matched_keywords.append(keyword_expr)
            
            else:
                # 简单匹配
                if keyword_expr in text:
                    matched_keywords.append(keyword_expr)
                    start = 0
                    while True:
                        pos = text.find(keyword_expr, start)
                        if pos == -1:
                            break
                        match_positions.append((pos, pos + len(keyword_expr)))
                        start = pos + 1
        
        return {
            "matched": len(matched_keywords) > 0,
            "matched_keywords": matched_keywords,
            "match_count": len(matched_keywords),
            "match_positions": match_positions
        }


class RuleEngine:
    """规则引擎"""
    
    def __init__(self, rules_path: str = "data/negative_rules.json"):
        """初始化规则引擎"""
        self.rules_path = Path(rules_path)
        self.rules = self._load_rules()
    
    def _load_rules(self) -> List[Dict]:
        """加载规则库"""
        if self.rules_path.exists():
            with open(self.rules_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def apply_rules(self, text: str, context: Dict = None) -> Dict:
        """应用规则
        
        Args:
            text: 待检测文本
            context: 上下文信息(平台/作者/时间等)
        
        Returns:
            {
                "is_negative": bool,
                "severity": str,
                "matched_rules": List[str],
                "confidence": float
            }
        """
        matched_rules = []
        severity_scores = {"normal": 1, "serious": 2, "urgent": 3}
        max_severity = "normal"
        total_confidence = 0.0
        
        for rule in self.rules:
            if self._match_rule(text, rule, context):
                matched_rules.append(rule.get("name", "unnamed"))
                
                # 更新严重程度
                rule_severity = rule.get("severity", "normal")
                if severity_scores.get(rule_severity, 0) > severity_scores.get(max_severity, 0):
                    max_severity = rule_severity
                
                # 累计置信度
                total_confidence += rule.get("confidence", 0.5)
        
        # 计算平均置信度
        avg_confidence = total_confidence / len(matched_rules) if matched_rules else 0.0
        
        return {
            "is_negative": len(matched_rules) > 0,
            "severity": max_severity,
            "matched_rules": matched_rules,
            "confidence": round(avg_confidence, 2)
        }
    
    def _match_rule(self, text: str, rule: Dict, context: Dict = None) -> bool:
        """匹配单条规则"""
        rule_type = rule.get("type", "keyword")
        
        if rule_type == "keyword":
            # 关键词匹配
            keywords = rule.get("keywords", [])
            return any(kw in text for kw in keywords)
        
        elif rule_type == "regex":
            # 正则表达式匹配
            pattern = rule.get("pattern", "")
            try:
                return bool(re.search(pattern, text))
            except re.error:
                return False
        
        elif rule_type == "boolean":
            # 布尔逻辑匹配
            expression = rule.get("expression", "")
            return self._evaluate_boolean(expression, text)
        
        elif rule_type == "context":
            # 上下文匹配
            if not context:
                return False
            conditions = rule.get("conditions", {})
            for key, value in conditions.items():
                if context.get(key) != value:
                    return False
            return True
        
        return False
    
    def _evaluate_boolean(self, expression: str, text: str) -> bool:
        """评估布尔表达式（安全实现，不使用 eval）
        
        支持:
        - AND: "关键词1 AND 关键词2"
        - OR: "关键词1 OR 关键词2"
        - NOT: "NOT 关键词"
        - 括号: "(关键词1 OR 关键词2) AND 关键词3"
        """
        try:
            # 使用安全的解析方式替代 eval
            return self._safe_evaluate_boolean(expression, text)
            
        except Exception as e:
            print(f"[警告] 布尔表达式求值失败: {expression}, {e}")
            return False
    
    def _safe_evaluate_boolean(self, expression: str, text: str) -> bool:
        """安全地评估布尔表达式（递归下降解析）"""
        import re
        
        # 预处理：标准化表达式
        expr = expression.strip()
        
        # 处理括号 - 递归解析
        while '(' in expr:
            # 找到最内层括号
            match = re.search(r'\(([^()]+)\)', expr)
            if not match:
                break
            inner_expr = match.group(1)
            inner_result = self._safe_evaluate_boolean(inner_expr, text)
            expr = expr.replace(f"({inner_expr})", str(inner_result), 1)
        
        # 处理 NOT
        not_pattern = r'NOT\s+([^\s()]+)'
        def replace_not(match):
            keyword = match.group(1)
            result = keyword not in text
            return str(result)
        expr = re.sub(not_pattern, replace_not, expr)
        
        # 处理 AND（优先级高于 OR）
        while ' AND ' in expr:
            parts = expr.split(' AND ', 1)
            left = self._evaluate_simple_expr(parts[0], text)
            right = self._safe_evaluate_boolean(parts[1], text) if (' AND ' in parts[1] or ' OR ' in parts[1]) else self._evaluate_simple_expr(parts[1], text)
            expr = str(left and right)
        
        # 处理 OR
        while ' OR ' in expr:
            parts = expr.split(' OR ', 1)
            left = self._evaluate_simple_expr(parts[0], text)
            right = self._evaluate_simple_expr(parts[1], text)
            expr = str(left or right)
        
        # 最终评估
        return self._evaluate_simple_expr(expr, text)
    
    def _evaluate_simple_expr(self, expr: str, text: str) -> bool:
        """评估简单表达式（单个关键词或布尔值）"""
        expr = expr.strip()
        
        # 如果是布尔值字符串
        if expr == 'True':
            return True
        if expr == 'False':
            return False
        
        # 如果是关键词，检查是否在文本中
        # 移除可能的引号
        keyword = expr.strip('"\'')
        return keyword in text
    
    def add_rule(self, rule: Dict):
        """添加规则"""
        self.rules.append(rule)
        self._save_rules()
    
    def remove_rule(self, rule_name: str):
        """删除规则"""
        self.rules = [r for r in self.rules if r.get("name") != rule_name]
        self._save_rules()
    
    def _save_rules(self):
        """保存规则库"""
        with open(self.rules_path, 'w', encoding='utf-8') as f:
            json.dump(self.rules, f, ensure_ascii=False, indent=2)

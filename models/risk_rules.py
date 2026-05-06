"""
风险规则引擎核心逻辑
"""
from typing import Dict, List, Tuple, Optional
from config import RISK_RULES, VAGUE_TERMS
from .schemas import ClauseCategory, RiskLevel


class RiskRuleEngine:
    """风险规则匹配引擎"""

    def __init__(self):
        self.rules = RISK_RULES
        self.vague_terms = VAGUE_TERMS

    def classify_clause(self, clause_text: str) -> Tuple[ClauseCategory, float]:
        """
        对条款进行分类
        返回: (类别, 置信度)
        """
        scores = {}

        # 关键词匹配
        keywords = {
            ClauseCategory.FINANCIAL: [
                "付款", "金额", "费用", "违约金", "罚金", "利息",
                "payment", "amount", "fee", "penalty", "interest", "currency"
            ],
            ClauseCategory.DATA_SECURITY: [
                "数据", "隐私", "保密", "加密", "个人信息", "跨境",
                "data", "privacy", "confidential", "encryption", "GDPR", "personal"
            ],
            ClauseCategory.PERFORMANCE: [
                "交付", "履约", "期限", "宽限", "终止", "续约",
                "delivery", "performance", "deadline", "grace", "termination", "renewal"
            ],
            ClauseCategory.LIABILITY: [
                "赔偿", "责任", "免责", "不可抗力", "保证",
                "liability", "indemnify", "warranty", "force majeure", "disclaimer"
            ]
        }

        clause_lower = clause_text.lower()

        for category, terms in keywords.items():
            score = sum(1 for term in terms if term.lower() in clause_lower)
            scores[category] = min(score / len(terms) * 3, 1.0)  # 归一化

        if not scores:
            return ClauseCategory.OTHER, 1.0

        best_category = max(scores, key=scores.get)
        return best_category, scores[best_category]

    def calculate_deviation(self, clause_text: str, category: ClauseCategory) -> Tuple[float, str, List[str]]:
        """
        计算条款与内部规则的偏离度
        返回: (偏离度分数, 匹配规则描述, 建议列表)
        """
        if category.value not in self.rules:
            return 0.0, "无匹配规则", []

        rule_set = self.rules[category.value]
        deviation_scores = []
        matched_rules = []
        suggestions = []

        for rule in rule_set['rules']:
            rule_deviation = self._check_rule_deviation(clause_text, rule)
            if rule_deviation > 0:
                deviation_scores.append(rule_deviation)
                matched_rules.append(rule['field'])
                if rule_deviation > 0.5:
                    suggestions.append(
                        f"建议将 '{rule['field']}' 调整至标准: {rule['standard']}"
                    )

        if not deviation_scores:
            return 0.0, "符合标准", []

        # 取最高偏离度
        max_deviation = max(deviation_scores)
        matched = ", ".join(matched_rules)

        return max_deviation, f"偏离规则: {matched}", suggestions

    def _check_rule_deviation(self, clause_text: str, rule: Dict) -> float:
        """
        检查单条规则的偏离度
        使用LLM辅助判断 + 关键词模式匹配
        """
        clause_lower = clause_text.lower()
        field = rule['field']

        # 检测是否存在相关字段
        field_keywords = {
            "payment_terms": ["付款", "支付", "payment", "net"],
            "penalty_rate": ["违约金", "罚金", "penalty", "liquidated damages"],
            "data_retention_period": ["保存", "保留", "retention", "storage period"],
            "cross_border_transfer": ["跨境", "cross-border", "transfer outside"],
            "encryption_standard": ["加密", "encryption", "AES", "cipher"],
            "breach_notification": ["通知", "告知", "notification", "breach"],
            "delivery_timeline": ["交付时间", "delivery", "timeline"],
            "grace_period": ["宽限期", "grace period", "cure period"],
            "termination_notice": ["终止通知", "termination", "notice period"],
            "liability_cap": ["责任上限", "赔偿上限", "liability cap", "maximum liability"],
            "indemnification_scope": ["赔偿范围", "indemnification", "hold harmless"],
            "force_majeure": ["不可抗力", "force majeure"]
        }

        keywords = field_keywords.get(field, [field])
        has_mention = any(kw in clause_lower for kw in keywords)

        if not has_mention:
            # 重要条款缺失，高偏离度
            if field in ["data_retention_period", "breach_notification", "liability_cap"]:
                return 0.8
            return 0.0

        # 检测模糊表述
        for vague_term in self.vague_terms:
            if vague_term.lower() in clause_lower:
                return 0.6

        # 基于数值规则的偏离检测
        if "max_deviation_days" in rule:
            import re
            days_match = re.findall(r'(\d+)\s*(?:天|day|日)', clause_lower)
            if days_match:
                days = int(days_match[0])
                if days > rule.get("standard_days", 30) + rule["max_deviation_days"]:
                    return 0.7

        return 0.2

    def determine_risk_level(self, deviation_score: float) -> RiskLevel:
        """根据偏离度确定风险等级"""
        from config import settings
        if deviation_score >= settings.high_risk_threshold:
            return RiskLevel.HIGH
        elif deviation_score >= settings.medium_risk_threshold:
            return RiskLevel.MEDIUM
        return RiskLevel.LOW

    def detect_vague_terms(self, clause_text: str) -> List[Dict[str, str]]:
        """检测模糊表述"""
        found_terms = []
        for term in self.vague_terms:
            if term.lower() in clause_text.lower():
                found_terms.append({
                    "term": term,
                    "suggestion": f"建议明确 '{term}' 的具体标准或时间节点"
                })
        return found_terms

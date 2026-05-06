"""
冲突检测Agent - 对比同一文档前后条款逻辑一致性
"""
from typing import List, Dict
from itertools import combinations
from .base_agent import BaseAgent
from models.schemas import ClauseInfo, ConflictResult, RiskLevel


class ConflictDetectorAgent(BaseAgent):
    """条款冲突检测Agent"""

    def __init__(self):
        super().__init__("ConflictDetectorAgent")

    async def process(self, clauses: List[ClauseInfo]) -> List[ConflictResult]:
        """检测条款间的逻辑冲突"""
        self.log_step("开始冲突检测", {"clause_count": len(clauses)})

        conflicts = []
        conflict_id = 0

        # 按类别分组比较
        categories = {}
        for clause in clauses:
            if clause.category.value not in categories:
                categories[clause.category.value] = []
            categories[clause.category.value].append(clause)

        # 同类别内两两比较
        for cat_clauses in categories.values():
            for clause_a, clause_b in combinations(cat_clauses, 2):
                conflict = await self._check_pair_conflict(clause_a, clause_b)
                if conflict:
                    conflict_id += 1
                    conflict.conflict_id = f"CONFL_{conflict_id:04d}"
                    conflicts.append(conflict)

        # 跨类别关键冲突检测(如宽限期与罚则)
        if 'performance' in categories and 'financial' in categories:
            for perf_clause in categories['performance']:
                for fin_clause in categories['financial']:
                    cross_conflict = self._check_cross_category(perf_clause, fin_clause)
                    if cross_conflict:
                        conflict_id += 1
                        cross_conflict.conflict_id = f"CONFL_{conflict_id:04d}"
                        conflicts.append(cross_conflict)

        self.log_step("冲突检测完成", {"conflict_count": len(conflicts)})
        return conflicts

    async def _check_pair_conflict(self, clause_a: ClauseInfo, clause_b: ClauseInfo) -> ConflictResult:
        """检查两个条款是否存在冲突"""
        prompt = f"""分析以下两个条款是否存在逻辑矛盾或数值不一致:

条款A: {clause_a.title}
内容: {clause_a.content[:800]}

条款B: {clause_b.title}
内容: {clause_b.content[:800]}

请判断是否存在冲突。如果存在，以JSON返回:
{{
    "has_conflict": true,
    "conflict_type": "logical_contradiction|value_inconsistency|definition_mismatch",
    "description": "冲突描述",
    "severity": "high|medium|low",
    "resolution": "解决建议"
}}
如果不存在冲突，返回: {{"has_conflict": false}}"""

        try:
            import json
            response = await self._call_llm(prompt)
            data = json.loads(response)

            if data.get('has_conflict'):
                return ConflictResult(
                    conflict_id="",
                    clause_a_id=clause_a.clause_id,
                    clause_b_id=clause_b.clause_id,
                    conflict_type=data.get('conflict_type', 'value_inconsistency'),
                    description=data.get('description', ''),
                    severity=RiskLevel(data.get('severity', 'medium')),
                    resolution_suggestion=data.get('resolution', '')
                )
        except:
            pass

        return None

    def _check_cross_category(self, perf_clause: ClauseInfo, fin_clause: ClauseInfo) -> ConflictResult:
        """跨类别冲突检测(如宽限期vs罚则)"""
        # 简化规则检测
        perf_text = perf_clause.content.lower()
        fin_text = fin_clause.content.lower()

        # 检测宽限期和罚则的冲突
        grace_match = 'grace' in perf_text or '宽限' in perf_text
        penalty_match = 'penalty' in fin_text or '罚' in fin_text or '违约金' in fin_text

        if grace_match and penalty_match:
            import re
            grace_days = re.findall(r'(\d+)\s*(?:天|day|日)', perf_text)
            penalty_immediate = '立即' in fin_text or 'immediate' in fin_text

            if grace_days and penalty_immediate:
                return ConflictResult(
                    conflict_id="",
                    clause_a_id=perf_clause.clause_id,
                    clause_b_id=fin_clause.clause_id,
                    conflict_type="logical_contradiction",
                    description=f"宽限期{grace_days[0]}天与立即罚则存在矛盾",
                    severity=RiskLevel.HIGH,
                    resolution_suggestion="建议统一宽限期与罚则生效时间"
                )

        return None
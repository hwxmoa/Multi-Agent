"""
汇总Agent - 合并所有结果，输出风险摘要
"""
from typing import List, Dict
from .base_agent import BaseAgent
from models.schemas import (
    ClauseInfo, RiskAssessment, ConflictResult,
    QuestionResult, RiskSummary, RiskLevel
)


class SummarizerAgent(BaseAgent):
    """汇总Agent"""

    def __init__(self):
        super().__init__("SummarizerAgent")

    async def process(self, data: Dict) -> RiskSummary:
        """
        合并所有Agent结果生成风险摘要
        data = {
            'document_id': str,
            'document_name': str,
            'clauses': List[ClauseInfo],
            'risk_assessments': List[RiskAssessment],
            'conflicts': List[ConflictResult],
            'questions': List[QuestionResult]
        }
        """
        self.log_step("开始生成风险摘要")

        clauses = data.get('clauses', [])
        assessments = data.get('risk_assessments', [])
        conflicts
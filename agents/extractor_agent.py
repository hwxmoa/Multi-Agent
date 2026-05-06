"""
抽取Agent - 抓取关键实体(金额、日期、违约条件)
"""
from typing import List
import re
import json
from .base_agent import BaseAgent
from models.schemas import ClauseInfo, ExtractedEntity


class ExtractorAgent(BaseAgent):
    """关键实体抽取Agent"""

    def __init__(self):
        super().__init__("ExtractorAgent")

    async def process(self, clauses: List[ClauseInfo]) -> List[ExtractedEntity]:
        """从条款列表中抽取关键实体"""
        self.log_step(f"开始实体抽取", {"clause_count": len(clauses)})

        all_entities = []

        # 规则抽取 + LLM抽取
        for clause in clauses:
            # 1. 规则匹配抽取金额和日期
            rule_entities = self._rule_based_extraction(clause)
            all_entities.extend(rule_entities)

            # 2. LLM抽取复杂实体 (采样处理)
            if len(all_entities) < 50 and clause.category.value != "other":
                llm_entities = await self._llm_extraction(clause)
                all_entities.extend(llm_entities)

        return all_entities

    def _rule_based_extraction(self, clause: ClauseInfo) -> List[ExtractedEntity]:
        """基于规则的实体抽取"""
        entities = []
        text = clause.content

        # 金额抽取
        amount_patterns = [
            (r'(\d+(?:,\d{3})*(?:\.\d{2})?)\s*(?:元|美元|USD|CNY|EUR|万元)', 'amount'),
            (r'(?:USD|CNY|EUR)\s*(\d+(?:,\d{3})*(?:\.\d{2})?)', 'amount'),
        ]

        for pattern, entity_type in amount_patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                entities.append(ExtractedEntity(
                    entity_type=entity_type,
                    value=match.group(),
                    context=text[max(0, match.start() - 50):match.end() + 50],
                    clause_id=clause.clause_id,
                    confidence=0.9
                ))

        # 日期抽取
        date_patterns = [
            r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)',
            r'(\d{1,2}\s*(?:January|February|March|April|May|June|July|August|September|October|November|December)\s*\d{4})',
        ]

        for pattern in date_patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                entities.append(ExtractedEntity(
                    entity_type='date',
                    value=match.group(),
                    context=text[max(0, match.start() - 50):match.end() + 50],
                    clause_id=clause.clause_id,
                    confidence=0.85
                ))

        return entities

    async def _llm_extraction(self, clause: ClauseInfo) -> List[ExtractedEntity]:
        """使用LLM抽取复杂实体"""
        prompt = f"""从以下条款中提取关键实体(违约金条件、责任限制、特殊约定):

条款: {clause.title}
内容: {clause.content[:1000]}

返回JSON数组，每个元素包含: entity_type, value, context, confidence"""

        try:
            response = await self._call_llm(prompt)
            json_match = re.search(r'\[.*\]', response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                return [
                    ExtractedEntity(
                        entity_type=item.get('entity_type', 'condition'),
                        value=item.get('value', ''),
                        context=item.get('context', ''),
                        clause_id=clause.clause_id,
                        confidence=item.get('confidence', 0.7)
                    )
                    for item in data
                ]
        except:
            pass

        return []
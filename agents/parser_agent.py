"""
解析Agent - 将PDF/Word/扫描件转换为结构化文本
"""
from typing import Dict, List, Any
import re
import json
from .base_agent import BaseAgent
from models.schemas import ClauseInfo, ClauseCategory


class ParserAgent(BaseAgent):
    """文档解析Agent"""

    def __init__(self):
        super().__init__("ParserAgent")

    async def process(self, file_path: str) -> Dict[str, Any]:
        """
        解析文档
        """
        self.log_step("开始解析文档", {"file": file_path})

        # 读取文本 (简化版，实际需集成PDF/DOCX解析库)
        with open(file_path, 'r', encoding='utf-8') as f:
            full_text = f.read()

        # 识别章节结构
        sections = self._identify_sections(full_text)
        self.log_step("章节识别完成", {"count": len(sections)})

        # 提取条款
        clauses = await self._extract_clauses(full_text, sections)
        self.log_step("条款提取完成", {"count": len(clauses)})

        return {
            'full_text': full_text,
            'sections': sections,
            'clauses': clauses,
            'metadata': {
                'file_path': file_path,
                'total_chars': len(full_text)
            }
        }

    def _identify_sections(self, text: str) -> List[Dict]:
        """识别文档章节结构"""
        sections = []
        lines = text.split('\n')

        patterns = [
            r'^(?:第[一二三四五六七八九十\d]+[章节条]|Article\s+\d+|Section\s+\d+)',
            r'^\d+[\.\)]\s+[A-Z\u4e00-\u9fff]',
        ]

        for i, line in enumerate(lines):
            for pattern in patterns:
                if re.match(pattern, line.strip()):
                    sections.append({
                        "title": line.strip(),
                        "line_number": i,
                        "level": 1 if "章" in line else (2 if "节" in line else 3)
                    })
                    break

        return sections

    async def _extract_clauses(self, text: str, sections: List[Dict]) -> List[ClauseInfo]:
        """提取具体条款"""
        clauses = []
        clause_id = 0

        system_prompt = """你是法律文档分析专家。请从文本中提取独立条款，并分类为:
financial(财务), data_security(数据安全), performance(履约时间), liability(责任), other(其他)
以JSON数组格式返回。"""

        # 分段处理
        chunk_size = 3000
        text_chunks = [text[i:i + chunk_size] for i in range(0, len(text), chunk_size)]

        for chunk in text_chunks[:10]:  # 限制处理前10段
            try:
                prompt = f"提取以下文本中的条款:\n\n{chunk}"
                response = await self._call_llm(prompt, system_prompt)

                # 提取JSON
                json_match = re.search(r'\[.*\]', response, re.DOTALL)
                if json_match:
                    extracted = json.loads(json_match.group())
                    for item in extracted:
                        clause_id += 1
                        clauses.append(ClauseInfo(
                            clause_id=f"CLS_{clause_id:04d}",
                            section=item.get('section', ''),
                            title=item.get('title', ''),
                            content=item.get('content', ''),
                            category=self._map_category(item.get('category', 'other'))
                        ))
            except Exception as e:
                self.log_step("条款提取异常", {"error": str(e)})
                continue

        return clauses

    def _map_category(self, category_str: str) -> ClauseCategory:
        mapping = {
            'financial': ClauseCategory.FINANCIAL,
            'data_security': ClauseCategory.DATA_SECURITY,
            'performance': ClauseCategory.PERFORMANCE,
            'liability': ClauseCategory.LIABILITY
        }
        return mapping.get(category_str.lower(), ClauseCategory.OTHER)